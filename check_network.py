import socket

def check_server():
    target_ip = "172.24.99.197"
    port = 8000
    print(f"--- 🛡️ Network Diagnostic ---")
    print(f"Checking if phone can reach Laptop at: {target_ip}:{port}")
    
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        # This checks if the port is actually listening on your Wi-Fi IP
        result = s.connect_ex((target_ip, port))
        if result == 0:
            print("✅ SUCCESS: Port 8000 is open and reachable!")
            print("Your phone should be able to log in now.")
        else:
            print("❌ FAILED: Port 8000 is blocked or the server isn't running.")
            print("Fix: Run uvicorn with '--host 0.0.0.0' in your other terminal.")
    except Exception as e:
        print(f"⚠️ ERROR: {e}")
    finally:
        s.close()

if __name__ == "__main__":
    check_server()
