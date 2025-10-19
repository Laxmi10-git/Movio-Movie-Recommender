import streamlit as st
import pandas as pd
import pickle
import requests

# ------------------------
# Load preprocessed data
# ------------------------
movies_dict = pickle.load(open('movies_dict.pkl', 'rb'))
movies = pd.DataFrame(movies_dict)
similarity = pickle.load(open('similarity.pkl', 'rb'))


# ------------------------
# Helper functions
# ------------------------
def fetch_movie_details(movie_id):
    """Fetch poster, url, genres, release year, overview from TMDB API."""
    response = requests.get(
        f'https://api.themoviedb.org/3/movie/{movie_id}?api_key=eec1af817c124ea3abc8d6c352f25061&language=en-US'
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

# App Title
st.markdown("""
<h1 style='color:black; font-family:sans-serif; font-weight:bold;'>
Movio 🎬 – Your Netflix-style Movie Companion
</h1>
<p style='color:#555; font-size:16px;'>Select a movie and get top recommendations in style!</p>
""", unsafe_allow_html=True)

# Movie selector and top N slider
selected_movie = st.selectbox("Choose a movie:", movies['title'].tolist())
top_n = st.slider("Number of recommendations:", 1, 10, 5)

if st.button("Show Recommendations 🔄"):
    recs = recommend(selected_movie, top_n)
    if not recs:
        st.warning("No recommendations found!")
    else:
        for movie in recs:
            cols = st.columns([1, 3])  # Poster left, details right
            with cols[0]:
                if movie['poster']:
                    st.image(movie['poster'], width=180)
            with cols[1]:
                # Movie title
                st.markdown(f"<h2 style='color:#1f77b4; font-weight:bold;'>{movie['title']} ({movie['year']})</h2>",
                            unsafe_allow_html=True)
                # Genre in italic and classy orange
                st.markdown(f"<p style='color:#d35400; font-style:italic; font-weight:600;'>{movie['genres']}</p>",
                            unsafe_allow_html=True)
                # Overview in light gray box
                st.markdown(f"""
                    <div style='background-color:#f9f9f9; border-radius:8px; padding:10px; color:#333; font-size:14px; line-height:1.6em;'>
                    {movie['overview'][:300]}...
                    </div>
                """, unsafe_allow_html=True)
                # TMDB link
                st.markdown(f"<a href='{movie['tmdb_url']}' style='color:#1f77b4; font-weight:bold;'>View on TMDB</a>",
                            unsafe_allow_html=True)
            st.markdown("<hr style='border:1px solid #eee;'>", unsafe_allow_html=True)
