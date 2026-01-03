import pandas as pd
from pytrends.request import TrendReq
from better_profanity import profanity
from textblob import TextBlob
import random

# --- CONFIGURATION ---
# List of browsers to mimic (Rotates to avoid detection)
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36'
]

def get_trends_data(keyword, region='US'):
    """
    Fetches 'Related Queries' with anti-blocking measures.
    Returns a DataFrame of 'Rising' trends.
    """
    try:
        # 1. Randomize the User-Agent
        current_agent = random.choice(USER_AGENTS)
        requests_args = {'headers': {'User-Agent': current_agent}}
        
        # 2. Connect (Note: retries/backoff removed to fix dependency bug)
        pytrends = TrendReq(hl='en-US', tz=360, requests_args=requests_args)
        
        print(f"🔍 Searching Google for '{keyword}' in '{region}'...")
        
        # 3. Build Payload
        # timeframe='now 7-d' looks at the last 7 days
        pytrends.build_payload([keyword], cat=0, timeframe='now 7-d', geo=region)
        
        # 4. Get Data
        related_queries = pytrends.related_queries()
        
        # Check if we actually got data structure
        if not related_queries or keyword not in related_queries:
            print(f"⚠️ Google returned no data structure for '{keyword}'")
            return pd.DataFrame()
            
        rising_data = related_queries[keyword]['rising']
        
        if rising_data is None or rising_data.empty:
            print(f"⚠️ No 'Rising' trends found for '{keyword}'. (Try a broader topic)")
            return pd.DataFrame()
            
        return rising_data

    except Exception as e:
        print(f"❌ ERROR: {e}")
        if "429" in str(e):
            print("💡 TIP: Rate limited. Wait 60 seconds.")
        return pd.DataFrame()

def analyze_risk(df, strictness_level=0.5):
    """
    Analyzes risk with adjustable sensitivity.
    strictness_level: A float between 0.1 (loose) and 0.9 (strict).
    """
    if df.empty:
        return df

    sentiments = []
    risk_flags = []
    
    # Calculate threshold
    # High strictness (0.9) means even slightly negative text (-0.1) is flagged.
    negative_threshold = - (1.0 - strictness_level) 

    for query in df['query']:
        # A. Profanity Check
        is_profane = profanity.contains_profanity(query)
        
        # B. Sentiment Check
        blob = TextBlob(query)
        sentiment_score = blob.sentiment.polarity
        
        # Risk Logic
        if is_profane:
             risk_flags.append("🔴 Toxic/Profane")
        elif sentiment_score < negative_threshold:
            risk_flags.append("🟠 Negative Sentiment")
        else:
            risk_flags.append("🟢 Safe")
            
        sentiments.append(round(sentiment_score, 2))

    df['sentiment_score'] = sentiments
    df['risk_status'] = risk_flags
    return df

# ---------------------------------------------------------
# TEST BLOCK: Runs ONLY if you execute this file directly
# ---------------------------------------------------------
if __name__ == "__main__":
    print("--- SCRIPT STARTED ---")
    
    # Test Topic
    test_topic = "Python"
    
    # 1. Fetch
    raw_data = get_trends_data(test_topic)
    
    # 2. Analyze
    if not raw_data.empty:
        # Test with default strictness
        analyzed_data = analyze_risk(raw_data, strictness_level=0.5)
        print("\n✅ SUCCESS! Data Received:")
        print(analyzed_data.head())
    else:
        print("\n❌ Failed to get data.")