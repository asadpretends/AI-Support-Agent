import sys
import sqlite3
import urllib.request
import urllib.error
import urllib.parse
import json

def check_sqlite():
    print("Checking SQLite...")
    try:
        conn = sqlite3.connect(":memory:")
        cursor = conn.cursor()
        cursor.execute("SELECT sqlite_version();")
        version = cursor.fetchone()[0]
        print(f"✅ SQLite is available (version: {version})")
        conn.close()
    except Exception as e:
        print(f"❌ Error with SQLite: {e}")
        sys.exit(1)

def check_ollama():
    print("Checking Ollama...")
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags")
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                models = [m['name'] for m in data.get('models', [])]
                if any(model.startswith("llama3.1") for model in models):
                    print("✅ Ollama is running and Llama 3.1 is available.")
                else:
                    print(f"⚠️ Ollama is running, but Llama 3.1 is not found. Installed models: {models}")
                    print("   Please run: ollama pull llama3.1")
            else:
                print("❌ Ollama responded with non-200 status.")
    except urllib.error.URLError:
        print("❌ Could not connect to Ollama. Make sure it is running locally.")
        print("   If you are running in Docker, the container will auto-pull the model.")

if __name__ == "__main__":
    check_sqlite()
    check_ollama()
    print("\nSystem checks completed.")
