# CineSage — Movie Recommendation Desktop App

A modern, responsive Python desktop application that recommends movies based on a content-based filtering algorithm. Built with `tkinter`, `customtkinter`, `pandas`, and `scikit-learn`.

![CineSage UI](assets/ui_mockup.png)

## 🌟 Features

- **Intelligent Recommendations**: Suggests movies based on keywords, cast, genres, and director using cosine similarity.
- **Instant Search**: Autocomplete search functionality for quick discovery.
- **TMDB Integration**: Seamlessly fetches movie posters, synopses, and details (falls back to a generated placeholder poster when unavailable).
- **Sleek UI**: Modern, dark-themed graphical user interface for a premium user experience.

## 📂 Project Structure

```text
├── app.py                  # Main application entry point
├── movie_dataset.csv       # Dataset used for the recommendation engine
├── requirements.txt        # Required Python dependencies
└── README.md               # Project documentation
```

## 🛠️ Requirements

- Python 3.10 or higher
- All required dependencies specified in `requirements.txt`

## 🚀 Setup & Installation

### 1. Clone the repository
```bash
git clone <your-github-repo-url>
cd <your-repo-folder>
```

### 2. Create a Virtual Environment (Optional but recommended)
**On Windows:**
```powershell
python -m venv venv
.\venv\Scripts\activate
```
*(If PowerShell blocks script execution, run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and try again)*

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Application
```bash
python app.py
```

## 🔑 TMDB API Key (Optional)

By default, the app uses beautifully generated placeholder posters if TMDB data is unavailable. To enhance the experience with actual movie posters, obtain a free API key from [TMDB](https://www.themoviedb.org/) and set it as an environment variable before running the app.

**Windows:**
```powershell
$env:TMDB_API_KEY="your_api_key_here"
python app.py
```

**macOS/Linux:**
```bash
export TMDB_API_KEY="your_api_key_here"
python app.py
```

## ⚙️ Notes

- Ensure that `movie_dataset.csv` is located in the same root directory as `app.py`.
- Allow a few seconds for the dataset to load initially. Application speed may vary based on your system performance when computing cosine similarity for the first time.

## 📄 License

This project is for educational purposes. Feel free to fork, modify, and improve it!
