import streamlit as st
import yt_dlp
import os
import uuid

st.set_page_config(page_title="YouTube Downloader", page_icon="🎬", layout="centered")

# 🔽 Title
st.title("🎬 YouTube Video & Audio Downloader")
st.markdown("Paste a YouTube video URL below to get started!")

# 🎥 Input
url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
mode = st.radio("Download Mode", options=["Video", "Audio Only"])
get_info_btn = st.button("🔍 Get Formats")

# Session variables
if "video_info" not in st.session_state:
    st.session_state.video_info = None
if "formats" not in st.session_state:
    st.session_state.formats = []
if "is_audio" not in st.session_state:
    st.session_state.is_audio = False


# 🔍 Get format info
def get_video_info(url):
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            info = ydl.extract_info(url, download=False)
        formats = info.get('formats', [])

        video_formats = []
        audio_formats = []

        for f in formats:
            ext = f.get('ext')
            if ext not in ['mp4', 'webm', 'mkv']:
                continue

            if f.get('vcodec') != 'none' and f.get('height'):
                video_formats.append(f)
            elif f.get('acodec') != 'none' and f.get('vcodec') == 'none' and f.get('abr'):
                audio_formats.append(f)

        # Deduplicate and sort
        video_formats = sorted(
            {f['height']: f for f in video_formats if f.get('height')}.values(),
            key=lambda x: x.get('height', 0), reverse=True
        )
        audio_formats = sorted(
            {f['abr']: f for f in audio_formats if f.get('abr')}.values(),
            key=lambda x: x.get('abr', 0), reverse=True
        )

        return info, audio_formats if mode == "Audio Only" else video_formats
    except Exception as e:
        return None, f"❌ Error: {str(e)}"


# 🚀 Get Formats
if get_info_btn and url:
    with st.spinner("Fetching formats..."):
        info, formats = get_video_info(url)
        if isinstance(formats, str):
            st.error(formats)
        else:
            st.session_state.video_info = info
            st.session_state.formats = formats
            st.session_state.is_audio = (mode == "Audio Only")


# 📋 Show formats and download
if st.session_state.formats:
    st.success("✅ Formats loaded!")

    selected = st.selectbox(
        "Select Quality",
        options=[f"{i+1}. {f.get('height', f.get('abr'))}p - {f.get('ext')} - {'🔊' if f.get('acodec') != 'none' else '🔇'}"
                 for i, f in enumerate(st.session_state.formats)]
    )

    download_btn = st.button("⬇️ Download Now")

    if download_btn:
        index = int(selected.split('.')[0]) - 1
        selected_format = st.session_state.formats[index]
        format_id = selected_format['format_id']
        is_audio = st.session_state.is_audio
        video_info = st.session_state.video_info

        # 🧹 Clean title
        title = "".join(c for c in video_info['title'] if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{title}_{uuid.uuid4().hex[:6]}.%(ext)s"

        output_dir = "downloads"
        os.makedirs(output_dir, exist_ok=True)

        ydl_opts = {
            'format': format_id if is_audio or selected_format.get('acodec') != 'none'
                      else f"{format_id}+bestaudio",
            'outtmpl': os.path.join(output_dir, filename),
            'quiet': True,
        }

        if not is_audio and selected_format.get('acodec') == 'none':
            ydl_opts['merge_output_format'] = 'mp4'

        try:
            with st.spinner("📥 Downloading..."):
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_info['webpage_url']])

            # Find downloaded file
            base_name = filename.replace('.%(ext)s', '')
            for file in os.listdir(output_dir):
                if file.startswith(base_name):
                    filepath = os.path.join(output_dir, file)
                    with open(filepath, 'rb') as f:
                        st.success(f"✅ Download ready: {file}")
                        st.download_button("📂 Click to Download", f, file_name=file)
                    break
            else:
                st.error("❌ File not found after download.")

        except Exception as e:
            st.error(f"Download failed: {str(e)}")
