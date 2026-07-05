"""
Movio — A Netflix-style, content-based movie recommender built with Streamlit.

Given a movie the user likes, Movio finds the most similar titles using a
precomputed similarity matrix, enriches them with live data from TMDB
(posters, genres, overview), and personalizes future recommendations based
on how the user rates what it suggests.
"""

import streamlit as st
import pandas as pd
import pickle
import requests
import os
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

# Load environment variables from the .env file
load_dotenv()
TMDB_API_KEY = os.getenv("TMDB_API_KEY")

# ------------------------
# Load preprocessed data
# ------------------------
movies_dict = pickle.load(open('movies_dict.pkl', 'rb'))
movies = pd.DataFrame(movies_dict)
similarity = pickle.load(open('similarity.pkl', 'rb'))


# ------------------------
# Network Setup
# ------------------------
session = requests.Session()
retries = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504]
)
session.mount('https://', HTTPAdapter(max_retries=retries))


# ------------------------
# Helper functions
# ------------------------
@st.cache_data(ttl=3600)
def fetch_movie_details(movie_id):
    """Fetch poster, url, genres, release year, overview from TMDB API."""
    try:
        response = session.get(
            f'https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}&language=en-US',
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
        )
        response.raise_for_status()
    except requests.exceptions.RequestException:
        return (
            "https://via.placeholder.com/200x300?text=No+Image",
            "#",
            "N/A",
            "N/A",
            "Unable to fetch updated movie details from the server right now."
        )

    data = response.json()

    poster = "https://image.tmdb.org/t/p/w500/" + data['poster_path'] if data.get(
        'poster_path') else "https://via.placeholder.com/200x300?text=No+Image"
    url = f"https://www.themoviedb.org/movie/{movie_id}"
    genres = ', '.join([g['name'] for g in data.get('genres', [])]) if data.get('genres') else 'N/A'
    year = data.get('release_date', '')[:4] if data.get('release_date') else 'N/A'
    overview = data.get('overview', 'No description available.')

    return poster, url, genres, year, overview


def recommend(movie_name, top_n=5):
    """Return top_n recommendations with details."""
    if movie_name not in movies['title'].values:
        return []

    movie_index = movies[movies['title'] == movie_name].index[0]
    distances = similarity[movie_index]
    recommended_indices = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:top_n + 1]

    recommended_movies = []
    for i in recommended_indices:
        idx = i[0]
        movie_id = movies.iloc[idx]['movie_id']
        poster, url, genres, year, overview = fetch_movie_details(movie_id)
        recommended_movies.append({
            'title': movies.iloc[idx]['title'],
            'poster': poster,
            'tmdb_url': url,
            'genres': genres,
            'year': year,
            'overview': overview
        })
    return recommended_movies


# ------------------------
# Streamlit UI
# ------------------------
st.set_page_config(page_title="Movio 🎬", layout="wide")

# App Title - Replaced with native text commands to support adaptive dark/light mode switching smoothly
st.title("Movio 🎬 – Your Netflix-style Movie Companion")
st.caption("Select a movie and get top recommendations in style!")

# Movie selector and top N slider
selected_movie = st.selectbox("Choose a movie:", movies['title'].tolist())
top_n = st.slider("Number of recommendations:", 1, 10, 5)

if st.button("Show Recommendations 🔄"):
    recs = recommend(selected_movie, top_n)
    if not recs:
        st.warning("No recommendations found!")
    else:
        for movie in recs:
            cols = st.columns([1, 3])
            with cols[0]:
                if movie['poster']:
                    st.image(movie['poster'], width=180)
            with cols[1]:
                # Movie title - Color set to inherit default theme color (white on dark, dark on light)
                st.markdown(f"<h2 style='font-weight:bold;'>{movie['title']} ({movie['year']})</h2>",
                            unsafe_allow_html=True)
                # Genre in italic and classy orange
                st.markdown(f"<p style='color:#d35400; font-style:italic; font-weight:600;'>{movie['genres']}</p>",
                            unsafe_allow_html=True)
                # Overview in an adaptive background gray container that looks good in both themes
                st.markdown(f"""
                    <div style='background-color:rgba(128, 128, 128, 0.1); border-radius:8px; padding:10px; font-size:14px; line-height:1.6em;'>
                    {movie['overview'][:300]}...
                    </div>
                """, unsafe_allow_html=True)
                # TMDB link
                st.markdown(f"<a href='{movie['tmdb_url']}' style='color:#1f77b4; font-weight:bold;'>View on TMDB</a>",
                            unsafe_allow_html=True)
            st.markdown("<hr style='border:1px solid rgba(128,128,128,0.2);'>", unsafe_allow_html=True)
