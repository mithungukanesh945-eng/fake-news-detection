import streamlit as st
import os
import joblib
import pandas as pd
import json
import re
import random
from main import predict_news, clean_text, MODEL_PATH
from utils.news_fetcher import fetch_google_news

# ---------------------------------------------------------------------------
# 1. Page Configuration & Setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Truth News Detection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Initialize Session State
if "current_screen" not in st.session_state:
    st.session_state.current_screen = "onboarding"
if "scans" not in st.session_state:
    # Seed default mock scans from prototype
    st.session_state.scans = [
        {
            "doc_id": "8821-X",
            "time": "OCT 24, 14:22",
            "title": "Potential market manipulation detected in latest tech sector report",
            "label": "VERIFIED",
            "confidence": 92
        },
        {
            "doc_id": "9902-A",
            "time": "OCT 24, 11:05",
            "title": "Emergency health advisory regarding unidentified water contaminants in urban regions",
            "label": "DECEPTIVE",
            "confidence": 14
        },
        {
            "doc_id": "7712-B",
            "time": "OCT 23, 18:45",
            "title": "New legislation proposed for renewable energy incentives across EU territories",
            "label": "VERIFIED",
            "confidence": 88
        }
    ]

# Handle URL parameters for navigation & globe interactions
params = st.query_params
if "screen" in params:
    st.session_state.current_screen = params["screen"]
if "hotspot" in params:
    st.session_state.selected_hotspot = params["hotspot"]

# Load model
@st.cache_resource
def get_model():
    if not os.path.exists(MODEL_PATH):
        # Fallback inline training if needed
        import subprocess
        subprocess.run([".\\.venv\\Scripts\\python.exe", "main.py"])
    return joblib.load(MODEL_PATH)

try:
    model = get_model()
except Exception as e:
    model = None

# Helper to clear query params
def clear_params_and_goto(screen):
    st.query_params.clear()
    st.session_state.current_screen = screen
    st.rerun()

# ---------------------------------------------------------------------------
# 2. Custom CSS - Binds the exact Stitch prototype design tokens & styles
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    
    /* Base Reset */
    .stApp {
        background-color: #0a122a !important;
        color: #dbe1ff !important;
        font-family: 'Inter', sans-serif !important;
    }
    
    /* Header/Footer styling */
    .app-header {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 64px;
        background-color: #0a122a;
        border-bottom: 1px solid #414754;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 48px;
        z-index: 9999;
    }
    
    .header-title {
        font-size: 20px;
        font-weight: 700;
        color: #adc7ff;
        letter-spacing: -0.01em;
    }
    
    /* Technical styling */
    .tech-card {
        background-color: #131a33;
        border: 1px solid #414754;
        border-radius: 8px;
        padding: 16px;
        text-align: center;
    }
    
    .tech-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: #8b90a0;
        letter-spacing: 0.1em;
    }
    
    .tech-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 14px;
        color: #43ecdb;
    }
    
    /* Verification badges */
    .badge-verified {
        background-color: rgba(67, 236, 219, 0.1);
        color: #43ecdb;
        border: 1px solid #43ecdb;
        padding: 4px 8px;
        border-radius: 2px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    
    .badge-deceptive {
        background-color: rgba(255, 180, 171, 0.1);
        color: #ffb4ab;
        border: 1px solid #ffb4ab;
        padding: 4px 8px;
        border-radius: 2px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    
    /* Bottom Navigation Bar styling */
    .bottom-nav {
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100%;
        height: 64px;
        background-color: #171e37;
        border-top: 1px solid #414754;
        display: flex;
        justify-content: space-around;
        align-items: center;
        z-index: 9999;
        border-radius: 12px 12px 0 0;
        box-shadow: 0 -8px 24px rgba(0,0,0,0.5);
    }
    
    .nav-item {
        display: flex;
        flex-col: column;
        align-items: center;
        text-decoration: none;
        color: #c1c6d7;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        cursor: pointer;
        transition: all 0.2s;
    }
    
    .nav-item.active {
        color: #43ecdb;
    }
    
    .nav-item:hover {
        color: #43ecdb;
    }
    
    /* Editor Glow */
    .glow-teal {
        box-shadow: 0 0 12px rgba(0, 209, 193, 0.2);
        border: 1px solid #00cfbf !important;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 3. Screen 1: Guard Onboarding
# ---------------------------------------------------------------------------
if st.session_state.current_screen == "onboarding":
    # Navigation Bar
    st.markdown("""
    <div class="app-header">
        <span class="header-title">TRUTH NEWS DETECTION</span>
        <span style="color:#c1c6d7; cursor:pointer;" class="material-symbols-outlined">dark_mode</span>
    </div>
    <div style="margin-top: 80px;"></div>
    """, unsafe_allow_html=True)
    
    # 3D Animation Plane - newspaper scrolling to Morphing Shield
    # Render using native Three.js inside iframe
    three_html_logo = """
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r125/three.min.js"></script>
        <style>
            body { margin: 0; background: transparent; overflow: hidden; }
            #canvas-container { width: 100vw; height: 320px; }
        </style>
    </head>
    <body>
        <div id="canvas-container"></div>
        <script>
            const container = document.getElementById('canvas-container');
            const width = window.innerWidth;
            const height = 320;

            const scene = new THREE.Scene();
            const camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000);
            const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
            renderer.setSize(width, height);
            container.appendChild(renderer.domElement);

            const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
            scene.add(ambientLight);
            const pointLight = new THREE.PointLight(0x007BFF, 1.5, 100);
            pointLight.position.set(5, 5, 5);
            scene.add(pointLight);

            // Create Newspaper Scrolling Planes
            const newsGroup = new THREE.Group();
            const newsCount = 8;
            const newsItems = [];

            const canvas = document.createElement('canvas');
            canvas.width = 512;
            canvas.height = 512;
            const ctx = canvas.getContext('2d');

            function createNewsTexture(text, color) {
                ctx.fillStyle = '#0B132B';
                ctx.fillRect(0, 0, 512, 512);
                ctx.fillStyle = '#ffffff';
                ctx.font = 'bold 40px Inter, sans-serif';
                ctx.fillText('BREAKING NEWS', 20, 60);
                ctx.font = '20px Inter, sans-serif';
                ctx.fillStyle = '#A0A0A0';
                for (let i = 0; i < 15; i++) {
                    ctx.fillText('--------------------------------------------------', 20, 100 + i * 30);
                }
                ctx.fillStyle = color;
                ctx.font = 'bold 60px Inter, sans-serif';
                ctx.fillText(text, 100, 300);
                return new THREE.CanvasTexture(canvas);
            }

            const defaultTexture = createNewsTexture('NEWS FEED', '#43ecdb');

            for (let i = 0; i < newsCount; i++) {
                const geometry = new THREE.PlaneGeometry(2, 3);
                const material = new THREE.MeshPhongMaterial({ 
                    map: defaultTexture,
                    side: THREE.DoubleSide,
                    transparent: true,
                    opacity: 0.5
                });
                const news = new THREE.Mesh(geometry, material);
                news.position.set(Math.random() * 4 - 2, Math.random() * 4 - 2, -i * 2);
                news.rotation.z = Math.random() * 0.5 - 0.25;
                newsGroup.add(news);
                newsItems.push(news);
            }
            scene.add(newsGroup);

            // Shield Geometry
            const shieldShape = new THREE.Shape();
            shieldShape.moveTo(0, 1);
            shieldShape.quadraticCurveTo(1, 1, 1, 0);
            shieldShape.quadraticCurveTo(1, -1, 0, -1.5);
            shieldShape.quadraticCurveTo(-1, -1, -1, 0);
            shieldShape.quadraticCurveTo(-1, 1, 0, 1);

            const extrudeSettings = { depth: 0.2, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05 };
            const shieldGeometry = new THREE.ExtrudeGeometry(shieldShape, extrudeSettings);
            const shieldMaterial = new THREE.MeshPhongMaterial({ color: 0x007BFF, shininess: 100 });
            const shield = new THREE.Mesh(shieldGeometry, shieldMaterial);
            shield.scale.set(0.6, 0.6, 0.6);
            shield.position.z = 2;
            shield.visible = false;
            scene.add(shield);

            camera.position.z = 5;

            let time = 0;
            function animate() {
                requestAnimationFrame(animate);
                time += 0.01;
                const cycle = (time % 8);

                if (cycle < 3) {
                    newsGroup.visible = true;
                    shield.visible = false;
                    newsItems.forEach(item => {
                        item.position.z += 0.04;
                        if (item.position.z > 5) item.position.z = -12;
                        item.rotation.y += 0.01;
                    });
                } else if (cycle < 5) {
                    const t = (cycle - 3) / 2;
                    newsGroup.visible = false;
                    shield.visible = true;
                    shield.position.z = 5 - t * 4;
                    shield.material.color.setHex(0xFF3B30); // RED
                    shield.rotation.y += 0.04;
                } else {
                    const t = (cycle - 5) / 3;
                    shield.material.color.lerp(new THREE.Color(0x00D1C1), t); // Morph to TEAL
                    shield.rotation.y += 0.02;
                }
                renderer.render(scene, camera);
            }
            animate();
        </script>
    </body>
    </html>
    """
    
    st.components.v1.html(three_html_logo, height=320)
    
    # Text Description
    st.markdown("<p style='text-align:center; font-family:\"JetBrains Mono\"; color:#43ecdb; letter-spacing:0.2em; font-size:12px;'>OPERATIONAL STATUS: READY</p>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align:center; font-size:42px; font-weight:800;'>Welcome to <span style='color:#4a8eff;'>the Guard</span></h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#c1c6d7; max-w: 600px; margin:0 auto; font-size:16px;'>Identifying synthetic patterns and misinformation markers in real-time through advanced neural verification protocols.</p>", unsafe_allow_html=True)
    
    # Action area
    st.markdown("<br>", unsafe_allow_html=True)
    c_btn1, c_btn2, c_btn3 = st.columns([2, 1, 2])
    with c_btn2 as col_btn:
        if st.button("GET STARTED", use_container_width=True):
            st.session_state.current_screen = "dashboard"
            st.rerun()
            
    # Technical detail chips
    st.markdown("<br><br>", unsafe_allow_html=True)
    spec_cols = st.columns(4)
    specs = [
        {"lbl": "LATENCY", "val": "0.042ms"},
        {"lbl": "PRECISION", "val": "99.8%"},
        {"lbl": "ENGINES", "val": "128-CORE"},
        {"lbl": "PROTOCOL", "val": "V-TRUTH"}
    ]
    for idx, sp in enumerate(specs):
        with spec_cols[idx]:
            st.markdown(f"""
            <div class="tech-card">
                <div class="tech-label">{sp['lbl']}</div>
                <div class="tech-value">{sp['val']}</div>
            </div>
            """, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 4. Screen 2: Dashboard
# ---------------------------------------------------------------------------
elif st.session_state.current_screen == "dashboard":
    # Navigation Bar
    st.markdown("""
    <div class="app-header">
        <span class="header-title">TRUTH NEWS DETECTION</span>
        <span style="color:#c1c6d7; cursor:pointer;" class="material-symbols-outlined">dark_mode</span>
    </div>
    <div style="margin-top: 80px;"></div>
    """, unsafe_allow_html=True)
    
    # Neural Analyzer Area
    st.markdown("### NEURAL ANALYZER // V2.4")
    
    user_input = st.text_area(
        "Ingest text for neural scan...",
        height=200,
        placeholder="Paste news article here...",
        label_visibility="collapsed",
        key="dashboard_editor"
    )
    
    col_status, col_btn = st.columns([3, 1])
    with col_status:
        st.markdown("<p style='font-family:\"JetBrains Mono\"; font-style:italic; color:#8b90a0; font-size:12px; margin-top:8px;'>Waiting for input stream...</p>", unsafe_allow_html=True)
    with col_btn:
        if st.button("ANALYZE ARTICLE", use_container_width=True):
            if not user_input.strip():
                st.error("Please input an article first.")
            else:
                with st.spinner("Scanning narrative vectors..."):
                    result = predict_news(user_input, model=model)
                    
                # Map predictions to verified/deceptive tags
                lbl = "VERIFIED" if result["label"] == "REAL" else "DECEPTIVE"
                
                # Append to scans list
                new_scan = {
                    "doc_id": f"{random.randint(1000, 9999)}-{random.choice(['X','A','B','Y'])}",
                    "time": "JUST NOW",
                    "title": user_input[:80] + "...",
                    "label": lbl,
                    "confidence": int(result["confidence"])
                }
                st.session_state.scans.insert(0, new_scan)
                st.rerun()

    # Recent Scans Section
    st.markdown("<br><hr style='border-color:#414754;'><br>", unsafe_allow_html=True)
    st.markdown(f"### RECENT INTELLIGENCE SCANS (LOGGED: {len(st.session_state.scans) + 121})")
    
    grid_cols = st.columns(3)
    for idx, scan in enumerate(st.session_state.scans[:6]): # Show top 6
        with grid_cols[idx % 3]:
            badge_class = "badge-verified" if scan["label"] == "VERIFIED" else "badge-deceptive"
            badge_icon = "check_circle" if scan["label"] == "VERIFIED" else "warning"
            bar_color = "#43ecdb" if scan["label"] == "VERIFIED" else "#ffb4ab"
            
            st.markdown(f"""
            <div style="background-color:#131a33; border: 1px solid #414754; border-radius:8px; padding:16px; margin-bottom:16px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:12px;">
                    <div style="display:flex; align-items:center; gap:6px;">
                        <span style="color:{bar_color}; font-size:16px;" class="material-symbols-outlined">inventory_2</span>
                        <span style="font-family:'JetBrains Mono'; font-size:12px; color:#8b90a0;">DOC_ID: {scan['doc_id']}</span>
                    </div>
                    <span style="font-family:'JetBrains Mono'; font-size:11px; color:#8b90a0;">{scan['time']}</span>
                </div>
                <h4 style="font-size:15px; font-weight:600; line-height:1.4; color:#f3f4f6; margin-bottom:16px; min-height:42px;">{scan['title']}</h4>
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div class="{badge_class}">
                        <span class="material-symbols-outlined" style="font-size:12px;">{badge_icon}</span>
                        {scan['label']}
                    </div>
                    <div style="width:64px; height:4px; background-color:#2c344d; border-radius:2px; overflow:hidden;">
                        <div style="width:{scan['confidence']}%; height:100%; background-color:{bar_color};"></div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
    # Buffer spacing at bottom to prevent nav overlay
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # Bottom Navigation Bar
    st.markdown("""
    <div class="bottom-nav">
        <a class="nav-item active" onclick="parent.window.location.search = '?screen=dashboard'">
            <span class="material-symbols-outlined" style="font-variation-settings: 'FILL' 1;">qr_code_scanner</span>
            <span>Scan</span>
        </a>
        <a class="nav-item" onclick="parent.window.location.search = '?screen=intel'">
            <span class="material-symbols-outlined">insights</span>
            <span>Intel</span>
        </a>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 5. Screen 3: Intel Center (3D Globe)
# ---------------------------------------------------------------------------
elif st.session_state.current_screen == "intel":
    # Navigation Bar
    st.markdown("""
    <div class="app-header">
        <span class="header-title">TRUTH INTEL CENTER</span>
        <span style="color:#c1c6d7; cursor:pointer;" class="material-symbols-outlined">dark_mode</span>
    </div>
    <div style="margin-top: 80px;"></div>
    """, unsafe_allow_html=True)
    
    # Stats Bar
    stat_cols = st.columns(4)
    stat_data = [
        {"lbl": "GLOBAL SCANS", "val": "1,248,336", "color": "#adc7ff"},
        {"lbl": "CRITICAL THREATS", "val": "42,903", "color": "#ffb4ab"},
        {"lbl": "ACTIVE VECTORS", "val": "312", "color": "#43ecdb"},
        {"lbl": "SYSTEM SYNC", "val": "99.8%", "color": "#73d6d4"}
    ]
    for idx, sd in enumerate(stat_data):
        with stat_cols[idx]:
            st.markdown(f"""
            <div class="tech-card" style="padding:10px;">
                <div class="tech-label" style="font-size:10px;">{sd['lbl']}</div>
                <div style="font-family:'JetBrains Mono'; font-size:18px; color:{sd['color']};">{sd['val']}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    
    # Earth Globe Panel & Live Stream Dossier Columns
    col_globe, col_dossier = st.columns([3, 2])
    
    with col_globe:
        st.subheader("🌍 3D Global Misinformation Vectors")
        st.info("💡 Click on any active marker node on the earth to query live local vectors.")
        
        # Render interactive Three.js globe via iframe
        # Includes direct parent-level parameter passing via URL redirection
        three_html_globe = """
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
            <style>
                body { margin: 0; background: transparent; overflow: hidden; }
                #canvas-container { width: 100vw; height: 500px; }
            </style>
        </head>
        <body>
            <div id="canvas-container"></div>
            <script>
                const container = document.getElementById('canvas-container');
                const width = window.innerWidth;
                const height = 500;

                const scene = new THREE.Scene();
                const camera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000);
                const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
                renderer.setSize(width, height);
                container.appendChild(renderer.domElement);

                const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
                scene.add(ambientLight);
                const pointLight = new THREE.PointLight(0x007BFF, 1.5, 100);
                pointLight.position.set(10, 10, 10);
                scene.add(pointLight);

                const globeGroup = new THREE.Group();
                const earthGeometry = new THREE.SphereGeometry(2, 48, 48);

                // Draw Earth texture onto a canvas
                const canvas = document.createElement('canvas');
                canvas.width = 1024;
                canvas.height = 512;
                const ctx = canvas.getContext('2d');
                ctx.fillStyle = '#051424';
                ctx.fillRect(0, 0, 1024, 512);

                // Simplified landmasses
                ctx.fillStyle = '#0a3d62';
                ctx.fillRect(0, 0, 1024, 512);
                ctx.fillStyle = '#1e3a8a';
                
                // Americas
                ctx.beginPath(); ctx.arc(250, 200, 90, 0, Math.PI*2); ctx.fill();
                ctx.beginPath(); ctx.arc(320, 380, 80, 0, Math.PI*2); ctx.fill();
                // Africa / Europe
                ctx.beginPath(); ctx.arc(520, 300, 80, 0, Math.PI*2); ctx.fill();
                ctx.beginPath(); ctx.arc(500, 150, 70, 0, Math.PI*2); ctx.fill();
                // Asia
                ctx.beginPath(); ctx.arc(700, 200, 110, 0, Math.PI*2); ctx.fill();
                // Australia
                ctx.beginPath(); ctx.arc(850, 380, 50, 0, Math.PI*2); ctx.fill();

                // Draw wireframe grid lines
                ctx.strokeStyle = 'rgba(0, 209, 193, 0.1)';
                ctx.lineWidth = 1;
                for (let i = 0; i < 1024; i += 32) {
                    ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 512); ctx.stroke();
                }
                for (let i = 0; i < 512; i += 32) {
                    ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(1024, i); ctx.stroke();
                }

                const earthTexture = new THREE.CanvasTexture(canvas);
                const earthMaterial = new THREE.MeshPhongMaterial({ map: earthTexture, shininess: 10 });
                const earth = new THREE.Mesh(earthGeometry, earthMaterial);
                globeGroup.add(earth);

                // Atmosphere
                const atmosphereGeometry = new THREE.SphereGeometry(2.05, 48, 48);
                const atmosphereMaterial = new THREE.MeshBasicMaterial({
                    color: 0x007BFF,
                    wireframe: true,
                    transparent: true,
                    opacity: 0.05
                });
                const atmosphere = new THREE.Mesh(atmosphereGeometry, atmosphereMaterial);
                globeGroup.add(atmosphere);

                // Hotspots data points
                const hotspots = [];
                const newsData = [
                    { lat: 40.7128, lon: -74.0060, title: "United States", risk: "CRITICAL" },
                    { lat: 51.5074, lon: -0.1278, title: "United Kingdom", risk: "CRITICAL" },
                    { lat: 20.5937, lon: 78.9629, title: "India", risk: "NEUTRAL" },
                    { lat: -23.5505, lon: -46.6333, title: "Brazil", risk: "SUSPECT" }
                ];

                function latLonToVector3(lat, lon, radius) {
                    const phi = (90 - lat) * (Math.PI / 180);
                    const theta = (lon + 180) * (Math.PI / 180);
                    return new THREE.Vector3(
                        -radius * Math.sin(phi) * Math.cos(theta),
                        radius * Math.cos(phi),
                        radius * Math.sin(phi) * Math.sin(theta)
                    );
                }

                newsData.forEach(data => {
                    const pos = latLonToVector3(data.lat, data.lon, 2);
                    const geometry = new THREE.SphereGeometry(0.06, 16, 16);
                    const color = data.risk === 'CRITICAL' ? 0xFF3B30 : (data.risk === 'SUSPECT' ? 0x43ecdb : 0xadc7ff);
                    const material = new THREE.MeshBasicMaterial({ color: color });
                    const point = new THREE.Mesh(geometry, material);
                    point.position.copy(pos);

                    const ringGeo = new THREE.RingGeometry(0.08, 0.12, 16);
                    const ringMat = new THREE.MeshBasicMaterial({ color: color, side: THREE.DoubleSide, transparent: true, opacity: 0.6 });
                    const ring = new THREE.Mesh(ringGeo, ringMat);
                    ring.position.copy(pos.clone().multiplyScalar(1.01));
                    ring.lookAt(new THREE.Vector3(0,0,0));

                    const hotspotGroup = new THREE.Group();
                    hotspotGroup.add(point);
                    hotspotGroup.add(ring);
                    hotspotGroup.userData = data;

                    earth.add(hotspotGroup);
                    hotspots.push(hotspotGroup);
                });

                scene.add(globeGroup);
                camera.position.z = 5;

                // Mouse interaction
                const raycaster = new THREE.Raycaster();
                const mouse = new THREE.Vector2();

                window.addEventListener('click', (event) => {
                    const rect = renderer.domElement.getBoundingClientRect();
                    mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
                    mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

                    raycaster.setFromCamera(mouse, camera);
                    const intersects = raycaster.intersectObjects(earth.children, true);

                    if (intersects.length > 0) {
                        let obj = intersects[0].object;
                        while(obj.parent && !obj.userData.title) { obj = obj.parent; }
                        if (obj.userData.title) {
                            // Redirect parent window setting query params
                            window.parent.location.href = window.parent.location.origin + window.parent.location.pathname + "?screen=intel&hotspot=" + encodeURIComponent(obj.userData.title);
                        }
                    }
                });

                function animate() {
                    requestAnimationFrame(animate);
                    earth.rotation.y += 0.003;
                    const time = Date.now() * 0.004;
                    hotspots.forEach(h => {
                        h.children[1].scale.set(1 + Math.sin(time)*0.15, 1 + Math.sin(time)*0.15, 1);
                    });
                    renderer.render(scene, camera);
                }
                animate();
            </script>
        </body>
        </html>
        """
        st.components.v1.html(three_html_globe, height=500)

    with col_dossier:
        # Display selected country details or fall back to default
        active_country = st.session_state.get("selected_hotspot", "United States")
        st.subheader(f"📂 Local Dossier: {active_country}")
        
        # Pull live local news feeds based on active node click
        with st.spinner("Fetching dossier news feed..."):
            dossier_news = fetch_google_news(active_country)
            
        if not dossier_news:
            st.warning(f"No active news markers logged in the '{active_country}' sector.")
        else:
            # Render first 4 articles with analysis buttons
            for idx, art in enumerate(dossier_news[:4]):
                st.markdown(f"""
                <div style="background-color:#131a33; border: 1px solid #414754; border-radius:8px; padding:16px; margin-bottom:12px;">
                    <h4 style="font-size:14px; font-weight:700; color:#adc7ff; margin-bottom:6px;">{art['title']}</h4>
                    <p style="font-size:12px; color:#c1c6d7; line-height:1.4; margin-bottom:12px;">{art['description'][:140]}...</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Check truthness button linking back to analysis engine
                btn_key = f"dossier_check_{idx}_{art['title'][:10]}"
                if st.button("RUN DEEP ANALYSIS", key=btn_key, use_container_width=True):
                    with st.spinner("Analyzing text using NLTK Naive Bayes..."):
                        content_to_analyze = f"{art['title']} {art['description']}"
                        result = predict_news(content_to_analyze, model=model)
                        
                    lbl = "VERIFIED" if result["label"] == "REAL" else "DECEPTIVE"
                    
                    # Store scan entry
                    new_scan = {
                        "doc_id": f"{random.randint(1000, 9999)}-{random.choice(['X','A','B','Y'])}",
                        "time": "JUST NOW",
                        "title": art['title'],
                        "label": lbl,
                        "confidence": int(result["confidence"])
                    }
                    st.session_state.scans.insert(0, new_scan)
                    
                    # Show result alert
                    if lbl == "VERIFIED":
                        st.success(f"Analysis Complete: VERIFIED (Confidence: {result['confidence']}%)")
                    else:
                        st.error(f"Analysis Complete: DECEPTIVE (Confidence: {result['confidence']}%)")
                        
    # Insights Bento Grid at bottom
    st.markdown("<br><hr style='border-color:#414754;'><br>", unsafe_allow_html=True)
    st.markdown("### SYSTEM LOGS // INSIGHTS")
    bento_cols = st.columns(3)
    bento_items = [
        {"icon": "trending_up", "title": "Viral Surge", "desc": "24% increase in synthetic narrative propagation in EU sectors over the last 48 hours.", "color": "#43ecdb"},
        {"icon": "warning", "title": "Botnet #492", "desc": "New high-persistence botnet identified spanning 14 server nodes in Eastern Europe.", "color": "#ffb4ab"},
        {"icon": "security", "title": "Defense Status", "desc": "8,200 malicious links successfully flagged and reported to global registrars today.", "color": "#adc7ff"}
    ]
    for idx, bi in enumerate(bento_items):
        with bento_cols[idx]:
            st.markdown(f"""
            <div style="background-color:#131a33; border: 1px solid #414754; border-radius:8px; padding:16px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                    <span class="material-symbols-outlined" style="color:{bi['color']};">{bi['icon']}</span>
                    <span style="font-family:'JetBrains Mono'; font-size:10px; color:#8b90a0;">LOG DATA</span>
                </div>
                <h4 style="font-size:15px; font-weight:600; color:#f3f4f6; margin-bottom:6px;">{bi['title']}</h4>
                <p style="font-size:12px; color:#c1c6d7; line-height:1.4;">{bi['desc']}</p>
            </div>
            """, unsafe_allow_html=True)
            
    # Buffer spacing at bottom to prevent nav overlay
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    # Bottom Navigation Bar
    st.markdown("""
    <div class="bottom-nav">
        <a class="nav-item" onclick="parent.window.location.search = '?screen=dashboard'">
            <span class="material-symbols-outlined">qr_code_scanner</span>
            <span>Scan</span>
        </a>
        <a class="nav-item active" onclick="parent.window.location.search = '?screen=intel'">
            <span class="material-symbols-outlined" style="font-variation-settings: 'FILL' 1;">insights</span>
            <span>Intel</span>
        </a>
    </div>
    """, unsafe_allow_html=True)
