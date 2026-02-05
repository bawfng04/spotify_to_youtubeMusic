import os
import time
import pandas as pd
from ytmusicapi import YTMusic
from difflib import SequenceMatcher
import re

THRESHOLD_TITLE = 0.55
THRESHOLD_ARTIST = 0.35
MAX_RESULTS = 15


def similarity(a, b):
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()


def normalize_artist(artist_str):
    # Xử lý separator khác nhau giữa Spotify và YTM
    artist_str = str(artist_str).lower()
    artist_str = re.sub(r"[;,&]", " ", artist_str)
    artist_str = re.sub(r"\s+", " ", artist_str).strip()
    return artist_str


def clean_title(text):
    text = str(text).lower()
    # Loại bỏ featured artist trong tên bài
    text = re.sub(r"\(feat\..*?\)", "", text)
    text = re.sub(r"\(with .*?\)", "", text)
    text = re.sub(r"\(ft\..*?\)", "", text)
    # Loại bỏ version info
    text = re.sub(r"- remix", "", text)
    text = re.sub(r"- live.*", "", text)
    text = re.sub(r"\(official.*?\)", "", text)
    text = re.sub(r"- recorded at.*", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_main_artist(artist_str):
    # Lấy artist đầu tiên (chính)
    main = re.split(r"[;,&]", str(artist_str))[0].strip()
    return main.lower()


if not os.path.exists("browser.json"):
    print("Browser.json not found. Run 'ytmusicapi browser' first.")
    exit()

yt = YTMusic("browser.json")
folder_path = "spotify_albums"

if not os.path.exists(folder_path):
    print(f"Folder '{folder_path}' not found.")
    exit()

files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]
if not files:
    print(f"No CSV files in '{folder_path}'.")
    exit()

print(f"Found {len(files)} playlists. Starting import...\n" + "=" * 50)

for i, filename in enumerate(files):
    file_path = os.path.join(folder_path, filename)
    playlist_name = filename.replace(".csv", "").replace("_", " ")

    print(f"\n[{i+1}/{len(files)}] Processing: {playlist_name}")

    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        print(f"CSV read error: {e}. Skipping.")
        continue

    try:
        desc = f"Imported from Spotify: {playlist_name}"
        playlist_id = yt.create_playlist(playlist_name, desc)
        print(f"   Created playlist ID: {playlist_id}")
    except Exception as e:
        print(f"Playlist creation error: {e}. Skipping.")
        continue

    video_ids = []
    not_found_log = []

    print(f"   Searching {len(df)} songs...")

    for index, row in df.iterrows():
        try:
            s_name = str(row.get("Track Name", row.get("Name", "")))
            s_artist = str(row.get("Artist Name(s)", row.get("Artist", "")))

            if not s_name or not s_artist:
                continue

            # Strategy 1: Search với full query
            query = f"{s_name} {s_artist}"
            search_results = yt.search(query, filter="songs", limit=MAX_RESULTS)

            best_match_id = None
            best_score = 0

            csv_title_clean = clean_title(s_name)
            csv_artist_norm = normalize_artist(s_artist)
            csv_main_artist = extract_main_artist(s_artist)

            if search_results:
                for result in search_results:
                    if result.get("resultType") != "song":
                        continue

                    ytm_artists = " ".join(
                        [a["name"] for a in result.get("artists", [])]
                    )
                    ytm_artist_norm = normalize_artist(ytm_artists)
                    ytm_main_artist = extract_main_artist(ytm_artists)

                    ytm_title_clean = clean_title(result.get("title", ""))

                    # Scoring với nhiều chiến lược
                    title_score = similarity(csv_title_clean, ytm_title_clean)

                    # Artist matching: check both full và main artist
                    artist_score_full = similarity(csv_artist_norm, ytm_artist_norm)
                    artist_score_main = similarity(csv_main_artist, ytm_main_artist)
                    artist_score = max(artist_score_full, artist_score_main)

                    combined_score = (title_score * 0.7) + (artist_score * 0.3)

                    if (
                        title_score >= THRESHOLD_TITLE
                        and artist_score >= THRESHOLD_ARTIST
                    ):
                        if combined_score > best_score:
                            best_score = combined_score
                            best_match_id = result["videoId"]

            # Strategy 2: Nếu không tìm thấy, thử search với main artist only
            if not best_match_id:
                query_simple = f"{csv_title_clean} {csv_main_artist}"
                search_results = yt.search(query_simple, filter="songs", limit=5)

                for result in search_results:
                    if result.get("resultType") != "song":
                        continue

                    ytm_title_clean = clean_title(result.get("title", ""))
                    title_score = similarity(csv_title_clean, ytm_title_clean)

                    if title_score >= 0.7:
                        best_match_id = result["videoId"]
                        break

            if best_match_id:
                video_ids.append(best_match_id)
            else:
                print(f"      Not found: {s_name} - {s_artist}")
                not_found_log.append(f"{s_name} - {s_artist}")

        except Exception as e:
            print(f"      Error: {e}")
            time.sleep(1)

    if video_ids:
        print(f"   Adding {len(video_ids)} songs to playlist...")
        chunk_size = 20

        for k in range(0, len(video_ids), chunk_size):
            chunk = video_ids[k : k + chunk_size]
            try:
                yt.add_playlist_items(playlist_id, chunk, duplicates=True)
                print(f"      Added batch {k // chunk_size + 1}: {len(chunk)} songs")
                time.sleep(2)
            except Exception as e:
                print(f"     Batch add error: {e}")
                time.sleep(5)

        print(f"   Success: {len(video_ids)}/{len(df)}")
    else:
        print("   No songs added.")

    if not_found_log:
        with open("import_errors.txt", "a", encoding="utf-8") as f:
            f.write(f"\n--- {playlist_name} ---\n")
            for item in not_found_log:
                f.write(f"{item}\n")
        print(f"   Logged {len(not_found_log)} errors to 'import_errors.txt'")

    time.sleep(3)

print("\n" + "=" * 50 + "\nImport completed.")
