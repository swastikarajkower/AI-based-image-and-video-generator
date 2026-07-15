import os
import uuid

from flask import Blueprint, request, jsonify, current_app, send_from_directory, abort
from flask_login import login_required, current_user

from extensions import db
from models import MediaItem
from ai_providers import (
    get_image_provider,
    get_video_provider,
    get_audio_provider,
    GenerationError,
)

api_bp = Blueprint("api", __name__)

ALLOWED_MEDIA_TYPES = {"image", "video", "audio"}


def _user_media_dir(user_id):
    path = os.path.join(current_app.config["GENERATED_FILES_DIR"], str(user_id))
    os.makedirs(path, exist_ok=True)
    return path


@api_bp.route("/api/generate", methods=["POST"])
@login_required
def generate_media():
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    media_type = (data.get("media_type") or "").strip().lower()

    if not prompt:
        return jsonify({"error": "Prompt is required."}), 400

    max_len = current_app.config.get("MAX_PROMPT_LENGTH", 1000)
    if len(prompt) > max_len:
        return jsonify({"error": f"Prompt must be under {max_len} characters."}), 400

    if media_type not in ALLOWED_MEDIA_TYPES:
        return jsonify({"error": "media_type must be one of image, video, audio."}), 400

    # Create a pending record first so it shows up in history even if generation fails
    item = MediaItem(
        user_id=current_user.id,
        prompt=prompt,
        media_type=media_type,
        status="pending",
    )
    db.session.add(item)
    db.session.commit()

    try:
        if media_type == "image":
            provider = get_image_provider(current_app.config)
            file_bytes, ext = provider.generate_image(prompt)
        elif media_type == "video":
            provider = get_video_provider(current_app.config)
            file_bytes, ext = provider.generate_video(prompt)
        else:  # audio
            provider = get_audio_provider(current_app.config)
            file_bytes, ext = provider.generate_audio(prompt)

        filename = f"{uuid.uuid4().hex}.{ext}"
        dest_dir = _user_media_dir(current_user.id)
        with open(os.path.join(dest_dir, filename), "wb") as f:
            f.write(file_bytes)

        item.filename = filename
        item.provider = provider.name
        item.status = "completed"
        db.session.commit()

        return jsonify({"success": True, "item": item.to_dict()}), 201

    except GenerationError as exc:
        item.status = "failed"
        item.error_message = str(exc)
        db.session.commit()
        return jsonify({"success": False, "error": str(exc), "item": item.to_dict()}), 502

    except Exception as exc:  # noqa: BLE001 - guard against unexpected provider errors
        item.status = "failed"
        item.error_message = "Unexpected server error during generation."
        db.session.commit()
        current_app.logger.exception("Unexpected generation error: %s", exc)
        return jsonify({"success": False, "error": "Unexpected server error.", "item": item.to_dict()}), 500


@api_bp.route("/api/history", methods=["GET"])
@login_required
def history():
    media_type = request.args.get("media_type")
    query = MediaItem.query.filter_by(user_id=current_user.id)
    if media_type in ALLOWED_MEDIA_TYPES:
        query = query.filter_by(media_type=media_type)
    items = query.order_by(MediaItem.created_at.desc()).limit(200).all()
    return jsonify({"items": [i.to_dict() for i in items]})


@api_bp.route("/api/media/<int:media_id>", methods=["DELETE"])
@login_required
def delete_media(media_id):
    item = MediaItem.query.filter_by(id=media_id, user_id=current_user.id).first()
    if not item:
        return jsonify({"error": "Not found"}), 404

    if item.filename:
        file_path = os.path.join(_user_media_dir(current_user.id), item.filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    db.session.delete(item)
    db.session.commit()
    return jsonify({"success": True})


@api_bp.route("/download/<int:media_id>")
@login_required
def download_media(media_id):
    item = MediaItem.query.filter_by(id=media_id, user_id=current_user.id).first()
    if not item or not item.filename or item.status != "completed":
        abort(404)

    directory = _user_media_dir(current_user.id)
    download_name = f"{item.media_type}_{item.id}_{item.filename}"
    return send_from_directory(directory, item.filename, as_attachment=True, download_name=download_name)
