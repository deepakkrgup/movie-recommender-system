import streamlit as st
import pickle
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
import gdown
import os
import sys
print(sys.executable)

file_id = "1ExaZwGubvCJ3sJFFevf8CIx1SXWIa0QZ"

if not os.path.exists("similarity.pkl"):
    gdown.download(f"https://drive.google.com/uc?id={file_id}", "similarity.pkl", quiet=False)

st.set_page_config(
    page_title="Movie Recommender System",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f172a 0%, #111827 45%, #1f2937 100%);
    color: white;
}

.block-container {
    padding-top: 4rem;
    padding-bottom: 2rem;
    max-width: 1250px;
}

.main-title {
    text-align: center;
    font-size: 3.2rem;
    font-weight: 800;
    color: white;
    margin-bottom: 0.2rem;
}

.sub-title {
    text-align: center;
    color: #cbd5e1;
    font-size: 1rem;
    margin-bottom: 2rem;
}

div[data-baseweb="select"] > div {
    min-height: 65px !important;
    font-size: 20px !important;
    border-radius: 14px !important;
    background: rgba(255,255,255,0.92) !important;
}

.stButton > button {
    width: 100%;
    min-height: 56px;
    font-size: 18px !important;
    font-weight: 700;
    border-radius: 14px;
    border: none;
    color: white;
    background: linear-gradient(90deg, #ef4444, #dc2626);
    box-shadow: 0 8px 24px rgba(220, 38, 38, 0.35);
    transition: 0.25s ease;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 28px rgba(220, 38, 38, 0.45);
}

.movie-name {
    text-align: center;
    color: #f8fafc;
    font-size: 18px;
    font-weight: 700;
    min-height: 56px;
    margin-bottom: 10px;
}

.stImage {
    margin-bottom: 18px !important;
}

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 14px;
    margin-top: 40px;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">Movie Recommender System</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Find movies similar to your favorites</div>', unsafe_allow_html=True)



@st.cache_resource
def create_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


session = create_session()


@st.cache_data(ttl=86400)
def fetch_poster(movie_id):
    if not movie_id:
        return "https://via.placeholder.com/500x750?text=No+ID"

    url = f'https://api.themoviedb.org/3/movie/{movie_id}?api_key=c6d6a893c36d0e4d0d99ba42f58bd514&language=en-US'

    try:
        time.sleep(0.05)
        response = session.get(url, timeout=10)

        if response.status_code == 200:
            data = response.json()
            poster_path = data.get('poster_path')
            if poster_path:
                return f"https://image.tmdb.org/t/p/w500/{poster_path}"
            else:
                return "https://via.placeholder.com/500x750?text=No+Poster"
        elif response.status_code == 429:
            time.sleep(2)
            return fetch_poster(movie_id)
        else:
            return "https://via.placeholder.com/500x750?text=API+Error"

    except:
        return "https://via.placeholder.com/500x750?text=Error"


def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]

    recommended_movie = []
    recommended_movie_posters = []

    with st.spinner('Fetching movie posters...'):
        for i in movies_list:
            movie_id = movies.iloc[i[0]].movie_id
            recommended_movie.append(movies.iloc[i[0]].title)
            poster = fetch_poster(movie_id)
            recommended_movie_posters.append(poster)

    return recommended_movie, recommended_movie_posters


@st.cache_resource
def load_data():
    movies_dic = pickle.load(open("movies_dic.pkl", "rb"))
    movies = pd.DataFrame(movies_dic)
    similarity = pickle.load(open("similarity.pkl", "rb"))
    return movies, similarity


try:
    movies, similarity = load_data()

    selected_movie_name = st.selectbox(
        'Select a movie you like:',
        movies['title'].values
    )

    if st.button('Recommend Movies', type='primary'):
        if selected_movie_name:
            names, posters = recommend(selected_movie_name)

            cols = st.columns(5)
            for idx, col in enumerate(cols):
                with col:
                    if idx < len(names):
                        st.markdown(f'<div class="movie-name">{names[idx]}</div>', unsafe_allow_html=True)
                        if posters[idx]:
                            st.image(posters[idx], width=220)
                        else:
                            st.image("https://via.placeholder.com/500x750?text=No+Poster", width=220)
        else:
            st.warning("Please select a movie")

    st.markdown('<div class="footer">Made with ❤️ using Streamlit | Movie data from TMDB</div>', unsafe_allow_html=True)

except FileNotFoundError as e:
    st.error(f"Data files not found: {e}")
    st.info("Make sure 'movies_dic.pkl' and 'similarity.pkl' are in the same directory")
except Exception as e:
    st.error(f"Error loading data: {e}")