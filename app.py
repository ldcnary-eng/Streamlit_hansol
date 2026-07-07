import streamlit as st
from openai import OpenAI
import json
import urllib.parse

st.set_page_config(page_title="🎵 AI 음악 추천", page_icon="🎵", layout="wide")

st.markdown("""
<style>
    .main-title {
        font-size: 2.5rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #1DB954, #191414);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        text-align: center;
        color: #888;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    .song-card {
        background: #1e1e2e;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
        border: 1px solid #333;
        transition: border-color 0.2s;
    }
    .song-card:hover {
        border-color: #1DB954;
    }
    .song-title {
        font-size: 1.1rem;
        font-weight: bold;
        color: #ffffff;
    }
    .song-artist {
        color: #1DB954;
        font-size: 0.95rem;
        cursor: pointer;
    }
    .song-meta {
        color: #999;
        font-size: 0.85rem;
        margin-top: 0.2rem;
    }
    .yt-btn {
        background: #FF0000;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 4px 12px;
        font-size: 0.8rem;
        text-decoration: none;
        font-weight: bold;
    }
    .section-header {
        font-size: 1.3rem;
        font-weight: bold;
        color: #1DB954;
        margin: 1.5rem 0 0.5rem 0;
        border-bottom: 2px solid #1DB954;
        padding-bottom: 0.3rem;
    }
    .stButton > button {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


def get_youtube_url(song_title: str, artist: str) -> str:
    query = f"{artist} {song_title} official"
    encoded = urllib.parse.quote(query)
    return f"https://www.youtube.com/results?search_query={encoded}"


def get_recommendations(client: OpenAI, survey: dict) -> list:
    prompt = f"""
당신은 음악 추천 전문가입니다. 아래 설문 결과를 바탕으로 사용자에게 딱 맞는 노래 10곡을 추천해주세요.

설문 결과:
- 선호 장르: {survey['genre']}
- 현재 기분/감정: {survey['mood']}
- 선호하는 시대: {survey['era']}
- 활동 상황: {survey['activity']}
- 선호하는 언어: {survey['language']}
- 좋아하는 가수 (있다면): {survey['favorite_artist'] or '없음'}

반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요:
{{
  "recommendations": [
    {{
      "title": "노래 제목",
      "artist": "가수명",
      "genre": "장르",
      "year": "발매연도",
      "reason": "이 노래를 추천하는 이유 (1~2문장)"
    }}
  ]
}}
"""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.8,
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("recommendations", [])


def get_artist_songs(client: OpenAI, artist: str, original_song: str) -> list:
    prompt = f"""
{artist}의 대표곡 및 인기곡 8곡을 추천해주세요. "{original_song}"은 제외해주세요.

반드시 아래 JSON 형식으로만 응답하세요:
{{
  "songs": [
    {{
      "title": "노래 제목",
      "artist": "{artist}",
      "year": "발매연도",
      "genre": "장르"
    }}
  ]
}}
"""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.7,
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("songs", [])


def render_song_card(song: dict, index: int, client: OpenAI, key_prefix: str = "main"):
    yt_url = get_youtube_url(song['title'], song['artist'])

    with st.container():
        col1, col2 = st.columns([8, 2])
        with col1:
            st.markdown(f"**{index}. {song['title']}**")
            artist_key = f"artist_{key_prefix}_{index}"
            if st.button(f"🎤 {song['artist']}", key=artist_key, help=f"{song['artist']}의 다른 노래 보기"):
                st.session_state.selected_artist = song['artist']
                st.session_state.selected_artist_from_song = song['title']
                st.session_state.artist_songs = None
                st.rerun()
            meta_parts = []
            if song.get('year'):
                meta_parts.append(song['year'])
            if song.get('genre'):
                meta_parts.append(song['genre'])
            if meta_parts:
                st.caption(" · ".join(meta_parts))
            if song.get('reason'):
                st.markdown(f"<span style='color:#aaa; font-size:0.88rem'>💡 {song['reason']}</span>", unsafe_allow_html=True)
        with col2:
            st.markdown(
                f'<a href="{yt_url}" target="_blank" style="background:#FF0000;color:white;padding:6px 14px;border-radius:6px;text-decoration:none;font-weight:bold;font-size:0.85rem">▶ YouTube</a>',
                unsafe_allow_html=True
            )
        st.divider()


# ── 세션 초기화 ──────────────────────────────────────────────
for key, default in [
    ("recommendations", None),
    ("selected_artist", None),
    ("selected_artist_from_song", None),
    ("artist_songs", None),
    ("survey_submitted", False),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ── UI ───────────────────────────────────────────────────────
st.markdown('<div class="main-title">🎵 AI 음악 추천 서비스</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">설문을 통해 당신에게 딱 맞는 음악을 찾아드려요</div>', unsafe_allow_html=True)

# ── 사이드바: API 키 & 설문 ──────────────────────────────────
with st.sidebar:
    st.header("⚙️ 설정")
    api_key = st.text_input(
        "OpenAI API Key",
        type="password",
        placeholder="sk-...",
        help="OpenAI API 키를 입력하세요. 키는 저장되지 않습니다.",
    )

    st.markdown("---")
    st.header("📋 취향 설문")

    genre = st.selectbox(
        "1. 선호하는 장르는?",
        ["팝 (Pop)", "발라드", "힙합/R&B", "록 (Rock)", "재즈/블루스", "클래식", "EDM/댄스", "인디", "트로트", "상관없음"],
    )
    mood = st.selectbox(
        "2. 지금 기분/감정은?",
        ["신나고 활기차게", "잔잔하고 평화롭게", "우울하고 감성적으로", "집중하고 싶게", "로맨틱하게", "에너지 충전이 필요해", "그냥 힐링"],
    )
    era = st.selectbox(
        "3. 선호하는 음악 시대는?",
        ["최신 (2020년대)", "2010년대", "2000년대", "1990년대", "1980년대 이전", "상관없음"],
    )
    activity = st.selectbox(
        "4. 현재 활동 상황은?",
        ["운동 중", "공부/업무 중", "드라이브 중", "집에서 휴식 중", "파티/모임", "잠들기 전", "상관없음"],
    )
    language = st.selectbox(
        "5. 선호하는 노래 언어는?",
        ["한국어 (K-POP/발라드)", "영어 (팝)", "일본어 (J-POP)", "상관없음"],
    )
    favorite_artist = st.text_input(
        "6. 좋아하는 가수가 있나요? (선택)",
        placeholder="예: IU, BTS, Taylor Swift...",
    )

    recommend_btn = st.button("🎵 노래 추천받기", type="primary", use_container_width=True)

# ── 추천 실행 ────────────────────────────────────────────────
if recommend_btn:
    if not api_key:
        st.error("왼쪽 사이드바에서 OpenAI API 키를 입력해주세요.")
    else:
        survey = {
            "genre": genre,
            "mood": mood,
            "era": era,
            "activity": activity,
            "language": language,
            "favorite_artist": favorite_artist,
        }
        with st.spinner("AI가 당신에게 맞는 노래를 찾고 있어요... 🎶"):
            try:
                client = OpenAI(api_key=api_key)
                songs = get_recommendations(client, survey)
                st.session_state.recommendations = songs
                st.session_state.selected_artist = None
                st.session_state.artist_songs = None
                st.session_state["_client_api_key"] = api_key
            except Exception as e:
                st.error(f"오류가 발생했습니다: {e}")

# ── 추천 결과 표시 ───────────────────────────────────────────
if st.session_state.recommendations:
    client = OpenAI(api_key=st.session_state.get("_client_api_key", api_key or ""))

    st.markdown('<div class="section-header">🎧 추천 노래 목록</div>', unsafe_allow_html=True)
    st.caption("가수 이름을 클릭하면 해당 가수의 다른 노래를 볼 수 있어요. YouTube 버튼으로 바로 감상하세요!")

    for i, song in enumerate(st.session_state.recommendations, 1):
        render_song_card(song, i, client, key_prefix="main")

# ── 가수 클릭 시 추가 추천 ───────────────────────────────────
if st.session_state.selected_artist:
    artist = st.session_state.selected_artist
    from_song = st.session_state.selected_artist_from_song

    st.markdown(f'<div class="section-header">🎤 {artist}의 다른 노래</div>', unsafe_allow_html=True)

    col_back, col_info = st.columns([2, 8])
    with col_back:
        if st.button("← 추천 목록으로 돌아가기"):
            st.session_state.selected_artist = None
            st.session_state.artist_songs = None
            st.rerun()
    with col_info:
        st.caption(f'"{from_song}" 외에 {artist}의 인기곡을 모아봤어요.')

    if st.session_state.artist_songs is None:
        stored_key = st.session_state.get("_client_api_key", "")
        if not stored_key and api_key:
            stored_key = api_key
        if stored_key:
            with st.spinner(f"{artist}의 노래를 찾고 있어요..."):
                try:
                    client = OpenAI(api_key=stored_key)
                    songs = get_artist_songs(client, artist, from_song)
                    st.session_state.artist_songs = songs
                except Exception as e:
                    st.error(f"오류: {e}")
                    st.session_state.artist_songs = []
        else:
            st.error("API 키가 필요합니다. 사이드바에서 입력해주세요.")

    if st.session_state.artist_songs:
        for i, song in enumerate(st.session_state.artist_songs, 1):
            render_song_card(song, i, None, key_prefix="artist")

# ── 초기 화면 ────────────────────────────────────────────────
if not st.session_state.recommendations and not st.session_state.selected_artist:
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**1️⃣ API 키 입력**\n\n왼쪽 사이드바에서 OpenAI API 키를 입력하세요.")
    with col2:
        st.info("**2️⃣ 설문 응답**\n\n장르, 기분, 시대 등 취향을 선택하세요.")
    with col3:
        st.info("**3️⃣ 추천 받기**\n\n버튼을 클릭하면 AI가 10곡을 추천해드려요!")

    st.markdown("---")
    st.markdown("### ✨ 서비스 특징")
    feat_col1, feat_col2, feat_col3 = st.columns(3)
    with feat_col1:
        st.success("🎯 **맞춤 추천**\n\n기분, 장르, 상황에 맞는 개인화된 음악 추천")
    with feat_col2:
        st.success("▶️ **YouTube 연결**\n\n추천된 노래를 YouTube에서 바로 감상")
    with feat_col3:
        st.success("🎤 **가수 탐색**\n\n가수 클릭으로 해당 가수의 다른 곡도 확인")
