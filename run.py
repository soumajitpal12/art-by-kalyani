#!/usr/bin/env python3
"""
🎨 ArtNest v2 – Run this to start the shop.
"""
from app import app, init_db

if __name__ == '__main__':
    print("=" * 55)
    print("  🎨  ArtNest – Handmade Art, Fabrics & Services")
    print("=" * 55)
    init_db()
    print("\n🚀  Server starting...")
    print("🌐  Shop:  http://127.0.0.1:5000")
    print("🔐  Admin: http://127.0.0.1:5000/admin")
    print("    Email:    soumajit.bca@gmail.com")
    print("    Password: Admin@1234")
    print("\n📧  Email & UPI: edit the .env file")
    print("Press CTRL+C to stop.\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
