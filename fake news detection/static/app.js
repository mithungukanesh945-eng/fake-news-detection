// ---------------------------------------------------------------------------
// 1. Navigation & State Routing
// ---------------------------------------------------------------------------
let activeCountry = "United States";
let activeHotspotData = null;

function switchScreen(screenName) {
    // Hide all screens
    document.querySelectorAll('.app-screen').forEach(screen => {
        screen.classList.remove('active');
        screen.style.display = 'none';
    });

    // Show selected screen
    const targetScreen = document.getElementById(`screen-${screenName}`);
    if (targetScreen) {
        targetScreen.style.display = 'block';
        setTimeout(() => targetScreen.classList.add('active'), 50);
    }

    // Toggle common app headers and navigation bar
    const commonHeader = document.getElementById('common-header');
    const commonNav = document.getElementById('common-nav');
    
    if (screenName === 'onboarding') {
        commonHeader.classList.add('hidden');
        commonNav.classList.add('hidden');
    } else {
        commonHeader.classList.remove('hidden');
        commonNav.classList.remove('hidden');
        
        // Update nav items
        document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
        if (screenName === 'dashboard') {
            document.getElementById('nav-scan').classList.add('active');
        } else if (screenName === 'intel') {
            document.getElementById('nav-intel').classList.add('active');
            // Resize Globe scene in case container bounds changed
            if (globeRenderer && globeCamera) {
                const container = document.getElementById('threejs-container-globe');
                globeCamera.aspect = container.clientWidth / container.clientHeight;
                globeCamera.updateProjectionMatrix();
                globeRenderer.setSize(container.clientWidth, container.clientHeight);
            }
        } else if (screenName === 'profile') {
            document.getElementById('nav-profile').classList.add('active');
        } else if (screenName === 'global') {
            document.getElementById('nav-global').classList.add('active');
            setTimeout(() => {
                initLeafletMap();
                if (leafletMap) {
                    leafletMap.invalidateSize();
                }
            }, 100);
            const currentFeedNode = document.getElementById('global-feed-title');
            const countryToLoad = currentFeedNode ? currentFeedNode.textContent : 'World';
            loadGlobalNews(countryToLoad === 'WORLDWIDE' ? 'World' : countryToLoad);
        }
    }

    // Load initial data for screen
    if (screenName === 'intel') {
        loadDossier(activeCountry);
    }
}

// ---------------------------------------------------------------------------
// 5. Global News Loading and Map Handling
// ---------------------------------------------------------------------------
let leafletMap = null;
let leafletGeoJsonLayer = null;

function initLeafletMap() {
    if (leafletMap) return;

    const mapContainer = document.getElementById('leaflet-map');
    if (!mapContainer) return;

    // Center map around coordinate 25, 0 with zoom 2
    leafletMap = L.map('leaflet-map', {
        minZoom: 1.5,
        maxZoom: 6,
        attributionControl: false
    }).setView([25, 0], 2);

    // Dark Matter tile layer
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        subdomains: 'abcd',
        maxZoom: 20
    }).addTo(leafletMap);

    // Fetch countries GeoJSON
    fetch('/static/countries.geojson')
        .then(res => res.json())
        .then(geoJsonData => {
            leafletGeoJsonLayer = L.geoJSON(geoJsonData, {
                style: function(feature) {
                    return {
                        fillColor: '#1e3a8a',
                        weight: 1,
                        opacity: 0.8,
                        color: '#414754', // Border color
                        fillOpacity: 0.3
                    };
                },
                onEachFeature: function(feature, layer) {
                    layer.on({
                        mouseover: function(e) {
                            const l = e.target;
                            l.setStyle({
                                fillOpacity: 0.7,
                                fillColor: '#43ecdb',
                                color: '#43ecdb'
                            });
                        },
                        mouseout: function(e) {
                            leafletGeoJsonLayer.resetStyle(e.target);
                        },
                        click: function(e) {
                            const countryName = feature.properties.name || feature.properties.name_long;
                            if (countryName) {
                                selectGlobalCountry(countryName);
                            }
                        }
                    });
                }
            }).addTo(leafletMap);
        })
        .catch(err => console.error('Failed to load map boundaries', err));
}

function selectGlobalCountry(countryName) {
    const nodeLbl = document.getElementById('current-global-node-lbl');
    const feedTitle = document.getElementById('global-feed-title');
    if (nodeLbl) nodeLbl.textContent = `${countryName.toUpperCase()} (REGIONAL NODE)`;
    if (feedTitle) feedTitle.textContent = countryName.toUpperCase();
    loadGlobalNews(countryName);
}

function loadGlobalNews(country = 'World') {
    const grid = document.getElementById('global-news-grid');
    if (!grid) return;
    grid.innerHTML = `<div class="col-span-full text-center py-16 text-xs font-mono text-secondary animate-pulse">CONNECTING TO REGIONAL NODE FEED [${country.toUpperCase()}] & VERIFYING SIGNALS...</div>`;
    
    const countLbl = document.getElementById('global-articles-count');
    if (countLbl) countLbl.textContent = 'RETRIEVING...';

    const url = `/api/global-news?country=${encodeURIComponent(country)}`;
    fetch(url)
        .then(res => res.json())
        .then(data => {
            if (!Array.isArray(data)) {
                grid.innerHTML = `<div class="col-span-full text-center py-16 text-xs font-mono text-error">INVALID DATA FROM NODE FEED</div>`;
                return;
            }
            if (data.length === 0) {
                grid.innerHTML = `<div class="col-span-full text-center py-16 text-xs font-mono text-outline">NO LIVE NEWS FEEDS FOUND FOR THIS REGION</div>`;
                if (countLbl) countLbl.textContent = '0 SIGNALS';
                return;
            }
            grid.innerHTML = '';
            if (countLbl) countLbl.textContent = `${data.length} SIGNALS AUDITED`;
            
            data.forEach(item => {
                const card = document.createElement('div');
                card.className = 'bg-surface-container border border-outline-variant/60 rounded-xl p-5 hover:border-primary transition-all duration-200 cursor-pointer relative overflow-hidden flex flex-col justify-between min-h-[220px] shadow-sm hover:shadow-md';
                
                const isTrue = item.label === "TRUE";
                
                // Card header: Badge & Confidence rating
                const cardHeader = document.createElement('div');
                cardHeader.className = 'flex justify-between items-center mb-3';
                
                const badge = document.createElement('span');
                badge.className = `inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono font-bold ${isTrue ? 'bg-secondary/15 text-secondary border border-secondary/30' : 'bg-error/15 text-error border border-error/30'}`;
                badge.innerHTML = isTrue ? '<span class="material-symbols-outlined text-[12px] font-bold">check_circle</span> VERIFIED' : '<span class="material-symbols-outlined text-[12px] font-bold">warning</span> DECEPTIVE';
                
                const confidence = document.createElement('span');
                confidence.className = `font-mono text-xs font-bold ${isTrue ? 'text-secondary' : 'text-error'}`;
                confidence.textContent = `${item.confidence}% CONF`;

                cardHeader.appendChild(badge);
                cardHeader.appendChild(confidence);
                
                // Body: Title
                const bodyContainer = document.createElement('div');
                bodyContainer.className = 'space-y-2 mb-4';

                const title = document.createElement('h4');
                title.className = 'text-primary font-bold text-sm line-clamp-3 leading-snug hover:text-white transition-colors';
                title.textContent = item.title || 'Untitled';
                bodyContainer.appendChild(title);
                
                // Footer: source
                const cardFooter = document.createElement('div');
                cardFooter.className = 'flex justify-between items-center border-t border-outline-variant/30 pt-3 text-[10px] font-mono text-outline';
                
                const source = document.createElement('span');
                source.textContent = `SRC: ${(item.source || 'UNKNOWN').toUpperCase()}`;
                
                const actionBtn = document.createElement('span');
                actionBtn.className = 'text-secondary hover:underline flex items-center gap-0.5';
                actionBtn.innerHTML = 'AUDIT REPORT <span class="material-symbols-outlined text-[12px]">arrow_right_alt</span>';

                cardFooter.appendChild(source);
                cardFooter.appendChild(actionBtn);

                card.appendChild(cardHeader);
                card.appendChild(bodyContainer);
                card.appendChild(cardFooter);
                
                // Modal trigger
                card.addEventListener('click', () => {
                    document.getElementById('modal-title').textContent = item.title || '';
                    document.getElementById('modal-source').textContent = `PUBLISHER: ${item.source || 'Unknown'}`;
                    document.getElementById('modal-explanation').textContent = item.explanation || 'No fact-check explanation was returned by the engine.';
                    
                    const alertBox = document.getElementById('modal-verdict-alert');
                    const alertIcon = document.getElementById('modal-verdict-icon');
                    const alertTitle = document.getElementById('modal-verdict-title');
                    const alertDesc = document.getElementById('modal-verdict-desc');
                    const confLabel = document.getElementById('modal-confidence-lbl');
                    const confBar = document.getElementById('modal-confidence-bar');
                    const urlBtn = document.getElementById('modal-url-btn');

                    if (isTrue) {
                        alertBox.className = "p-4 rounded-xl border border-secondary/35 bg-secondary/5 text-secondary flex items-start gap-3";
                        alertIcon.textContent = "verified_user";
                        alertTitle.textContent = "VERIFIED AUTHENTIC NEWS FEED";
                        alertDesc.textContent = "Google Gemini AI has audited this claim against credible regional publications and found no deceptive narrative patterns.";
                        confLabel.className = "font-mono text-sm text-secondary font-bold";
                        confBar.className = "h-full bg-secondary";
                    } else {
                        alertBox.className = "p-4 rounded-xl border border-error/35 bg-error/5 text-error flex items-start gap-3";
                        alertIcon.textContent = "warning";
                        alertTitle.textContent = "DECEPTIVE NEWS PATTERN DETECTED";
                        alertDesc.textContent = "Linguistic markers and source analysis indicate a high likelihood of disinformation or fabricated narrative claims.";
                        confLabel.className = "font-mono text-sm text-error font-bold";
                        confBar.className = "h-full bg-error";
                    }

                    confLabel.textContent = `${item.confidence}%`;
                    confBar.style.width = `${item.confidence}%`;

                    if (item.url) {
                        urlBtn.href = item.url;
                        urlBtn.style.display = 'flex';
                    } else {
                        urlBtn.style.display = 'none';
                    }

                    document.getElementById('global-modal').classList.remove('hidden');
                });
                
                grid.appendChild(card);
            });
        })
        .catch(err => {
            console.error('Failed to load global news', err);
            grid.innerHTML = `<div class="col-span-full text-center py-16 text-xs font-mono text-error">NODE CONNECTION TERMINATED BY SERVER</div>`;
        });
}


// ---------------------------------------------------------------------------
// 2. Profile & Settings Identity Management
// ---------------------------------------------------------------------------
let profile = {
    username: "ANALYST_729",
    location: "SEATTLE_VAULT_04",
    avatar: "https://lh3.googleusercontent.com/aida-public/AB6AXuC4mKLFLf3l-7N9PrYAonG3HzLRKlRoxhyYd-ZeZOe0RRQMDdvAHIgjGF2d1FgZcMczjLGJyalxfP13KQCcNHm4SYw9o7ndVTGyVnqAlwwn6JfVCgVLe2zdV5fzVgFom96_cPPqRsspntf7vbLy5dZEuowTjYrbogwjOya4-ysqTTd8DZOtAwT_grMe2lHPLKL8MwBvmPlFhzZtBKnwKeQiWt-sbrugkDHW_c9YA264zpF6AK0kInk1A7t-SJhl_RXMMINmhPNYPG4I",
    clearance: "L4"
};

function initProfile() {
    // Load profile from localStorage if exists
    const cached = localStorage.getItem('sentinel_profile');
    if (cached) {
        try {
            profile = JSON.parse(cached);
        } catch (e) {
            console.error("Error parsing cached profile", e);
        }
    }
    renderProfile();
}

function renderProfile() {
    // Render labels in AppBar and Profile Section
    document.getElementById('app-avatar-lbl').src = profile.avatar;
    document.getElementById('profile-avatar-lbl').src = profile.avatar;
    document.getElementById('profile-username-lbl').textContent = profile.username;
    document.getElementById('profile-location-lbl').textContent = profile.location;
    
    // Clearance badge
    const badge = document.getElementById('profile-clearance-badge');
    const clearanceLbl = document.getElementById('profile-clearance-lbl');
    badge.textContent = profile.clearance;
    
    if (profile.clearance === 'L4') {
        clearanceLbl.textContent = 'SENIOR CLEARANCE // ACTIVE';
        badge.className = "absolute -bottom-2 -right-2 bg-secondary text-on-secondary px-2 py-0.5 rounded-full font-mono text-[9px] font-bold";
    } else {
        clearanceLbl.textContent = `LEVEL ${profile.clearance.replace('L','')} CLEARANCE // RESTRICTED`;
        badge.className = "absolute -bottom-2 -right-2 bg-primary text-on-primary px-2 py-0.5 rounded-full font-mono text-[9px] font-bold";
    }
}

function openEditProfileModal() {
    document.getElementById('edit-username').value = profile.username;
    document.getElementById('edit-location').value = profile.location;
    document.getElementById('edit-avatar').value = profile.avatar;
    document.getElementById('edit-clearance').value = profile.clearance;
    
    const modal = document.getElementById('edit-profile-modal');
    modal.classList.remove('hidden');
}

function closeEditProfileModal() {
    const modal = document.getElementById('edit-profile-modal');
    modal.classList.add('hidden');
}

function saveProfile() {
    profile.username = document.getElementById('edit-username').value.trim() || profile.username;
    profile.location = document.getElementById('edit-location').value.trim() || profile.location;
    profile.avatar = document.getElementById('edit-avatar').value.trim() || profile.avatar;
    profile.clearance = document.getElementById('edit-clearance').value;
    
    localStorage.setItem('sentinel_profile', JSON.stringify(profile));
    renderProfile();
    closeEditProfileModal();
    
    // Log change to terminal
    appendTerminalLog(`ANALYST IDENTITY COMMITTED: ${profile.username} (${profile.clearance}) AT NODE ${profile.location}`);
}

function appendTerminalLog(text) {
    const term = document.getElementById('profile-terminal');
    if (term) {
        const p = document.createElement('p');
        p.innerHTML = `<span class="text-secondary">&gt;</span> ${text}`;
        term.appendChild(p);
        term.scrollTop = term.scrollHeight;
        if (term.children.length > 25) term.removeChild(term.children[1]);
    }
}

// ---------------------------------------------------------------------------
// 3. Three.js Logo Animation (Onboarding)
// ---------------------------------------------------------------------------
let logoScene, logoCamera, logoRenderer, logoGroup;
let logoNewsItems = [];

function initLogoAnimation() {
    const container = document.getElementById('threejs-container-logo');
    if (!container) return;

    const width = container.clientWidth;
    const height = 320;

    logoScene = new THREE.Scene();
    logoCamera = new THREE.PerspectiveCamera(70, width / height, 0.1, 1000);
    logoRenderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    logoRenderer.setSize(width, height);
    container.appendChild(logoRenderer.domElement);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.9);
    logoScene.add(ambientLight);
    const pointLight = new THREE.PointLight(0x007BFF, 2, 100);
    pointLight.position.set(5, 5, 5);
    logoScene.add(pointLight);

    // Create Scrolling News feed cards
    logoGroup = new THREE.Group();
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 256;
    const ctx = canvas.getContext('2d');

    ctx.fillStyle = '#0B132B';
    ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = '#43ecdb';
    ctx.font = 'bold 20px monospace';
    ctx.fillText('NARRATIVE VECTOR', 10, 40);
    ctx.font = '12px monospace';
    ctx.fillStyle = '#8b90a0';
    for (let i = 0; i < 8; i++) {
        ctx.fillText('---------------------------', 10, 80 + i * 20);
    }

    const texture = new THREE.CanvasTexture(canvas);

    for (let i = 0; i < 6; i++) {
        const geometry = new THREE.PlaneGeometry(1.6, 2.2);
        const material = new THREE.MeshPhongMaterial({
            map: texture,
            side: THREE.DoubleSide,
            transparent: true,
            opacity: 0.4
        });
        const newsPlane = new THREE.Mesh(geometry, material);
        newsPlane.position.set(Math.random() * 3 - 1.5, Math.random() * 2 - 1, -i * 2.5);
        newsPlane.rotation.z = Math.random() * 0.4 - 0.2;
        logoGroup.add(newsPlane);
        logoNewsItems.push(newsPlane);
    }
    logoScene.add(logoGroup);

    // Shield Logo Object
    const shieldShape = new THREE.Shape();
    shieldShape.moveTo(0, 1.2);
    shieldShape.quadraticCurveTo(1.2, 1.2, 1.2, 0);
    shieldShape.quadraticCurveTo(1.2, -1.2, 0, -1.8);
    shieldShape.quadraticCurveTo(-1.2, -1.2, -1.2, 0);
    shieldShape.quadraticCurveTo(-1.2, 1.2, 0, 1.2);

    const extrudeSettings = { depth: 0.25, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05 };
    const shieldGeometry = new THREE.ExtrudeGeometry(shieldShape, extrudeSettings);
    const shieldMaterial = new THREE.MeshPhongMaterial({ color: 0x4a8eff, shininess: 80 });
    const shieldMesh = new THREE.Mesh(shieldGeometry, shieldMaterial);
    shieldMesh.scale.set(0.5, 0.5, 0.5);
    shieldMesh.position.z = 2.5;
    shieldMesh.visible = false;
    logoScene.add(shieldMesh);

    logoCamera.position.z = 5;

    let time = 0;
    function animateLogo() {
        requestAnimationFrame(animateLogo);
        time += 0.01;
        const cycle = (time % 8);

        if (cycle < 3) {
            logoGroup.visible = true;
            shieldMesh.visible = false;
            logoNewsItems.forEach(item => {
                item.position.z += 0.03;
                if (item.position.z > 5) item.position.z = -10;
                item.rotation.y += 0.01;
            });
        } else if (cycle < 5) {
            const t = (cycle - 3) / 2;
            logoGroup.visible = false;
            shieldMesh.visible = true;
            shieldMesh.position.z = 5 - t * 4;
            shieldMesh.material.color.setHex(0xFF3B30); // RED (Deceptive)
            shieldMesh.rotation.y += 0.04;
        } else {
            const t = (cycle - 5) / 3;
            shieldMesh.material.color.lerp(new THREE.Color(0x00D1C1), t); // Morph to Verified TEAL
            shieldMesh.rotation.y += 0.01;
        }
        logoRenderer.render(logoScene, logoCamera);
    }
    animateLogo();
}

// ---------------------------------------------------------------------------
// 4. Three.js Earth Globe (Intel Page)
// ---------------------------------------------------------------------------
let globeScene, globeCamera, globeRenderer, earthObject, globeGroup;
let hotspotObjects = [];

function initGlobeAnimation() {
    const container = document.getElementById('threejs-container-globe');
    if (!container) return;

    const width = container.clientWidth;
    const height = container.clientHeight || 500;

    globeScene = new THREE.Scene();
    globeCamera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000);
    globeRenderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    globeRenderer.setSize(width, height);
    container.appendChild(globeRenderer.domElement);

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
    globeScene.add(ambientLight);
    const pointLight = new THREE.PointLight(0xadc7ff, 1.5, 100);
    pointLight.position.set(10, 10, 10);
    globeScene.add(pointLight);

    globeGroup = new THREE.Group();
    const earthGeometry = new THREE.SphereGeometry(2, 48, 48);

    // Create earth map canvas texture
    const canvas = document.createElement('canvas');
    canvas.width = 1024;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');
    
    // Space/Ocean background
    ctx.fillStyle = '#051424';
    ctx.fillRect(0, 0, 1024, 512);
    ctx.fillStyle = '#0a3d62';
    ctx.fillRect(0, 0, 1024, 512);
    ctx.fillStyle = '#1e3a8a';
    
    // Landmass circles
    ctx.beginPath(); ctx.arc(250, 200, 95, 0, Math.PI*2); ctx.fill(); // North America
    ctx.beginPath(); ctx.arc(320, 380, 85, 0, Math.PI*2); ctx.fill(); // South America
    ctx.beginPath(); ctx.arc(520, 300, 85, 0, Math.PI*2); ctx.fill(); // Africa
    ctx.beginPath(); ctx.arc(500, 140, 75, 0, Math.PI*2); ctx.fill(); // Europe
    ctx.beginPath(); ctx.arc(700, 210, 120, 0, Math.PI*2); ctx.fill(); // Asia
    ctx.beginPath(); ctx.arc(850, 380, 55, 0, Math.PI*2); ctx.fill(); // Australia

    // Grid coordinates
    ctx.strokeStyle = 'rgba(67, 236, 219, 0.1)';
    ctx.lineWidth = 1;
    for (let i = 0; i < 1024; i += 32) {
        ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, 512); ctx.stroke();
    }
    for (let i = 0; i < 512; i += 32) {
        ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(1024, i); ctx.stroke();
    }

    const earthTexture = new THREE.CanvasTexture(canvas);
    const earthMaterial = new THREE.MeshPhongMaterial({ map: earthTexture, shininess: 10 });
    earthObject = new THREE.Mesh(earthGeometry, earthMaterial);
    globeGroup.add(earthObject);

    // Atmosphere
    const atmosGeo = new THREE.SphereGeometry(2.04, 48, 48);
    const atmosMat = new THREE.MeshBasicMaterial({
        color: 0x00cfbf,
        wireframe: true,
        transparent: true,
        opacity: 0.04
    });
    const atmosMesh = new THREE.Mesh(atmosGeo, atmosMat);
    globeGroup.add(atmosMesh);

    // Hotspot locations
    const pointsData = [
        { lat: 40.7128, lon: -74.0060, title: "United States", risk: "CRITICAL", desc: "Coordinated social media narrative amplification detected in East Coast servers." },
        { lat: 51.5074, lon: -0.1278, title: "United Kingdom", risk: "CRITICAL", desc: "A 32% spike in generative-AI text patterns flagged in regional news networks." },
        { lat: 20.5937, lon: 78.9629, title: "India", risk: "NEUTRAL", desc: "Linguistic vectors remain stable. Routine indexing is active." },
        { lat: -23.5505, lon: -46.6333, title: "Brazil", risk: "SUSPECT", desc: "Suspicious political commentary network identified in Sao Paulo hubs." }
    ];

    function latLonToVec3(lat, lon, r) {
        const phi = (90 - lat) * (Math.PI / 180);
        const theta = (lon + 180) * (Math.PI / 180);
        return new THREE.Vector3(
            -r * Math.sin(phi) * Math.cos(theta),
            r * Math.cos(phi),
            r * Math.sin(phi) * Math.sin(theta)
        );
    }

    pointsData.forEach(p => {
        const pos = latLonToVec3(p.lat, p.lon, 2);
        const markerGeo = new THREE.SphereGeometry(0.06, 16, 16);
        const color = p.risk === 'CRITICAL' ? 0xFF3B30 : (p.risk === 'SUSPECT' ? 0x00cfbf : 0xadc7ff);
        
        const markerMat = new THREE.MeshBasicMaterial({ color: color });
        const marker = new THREE.Mesh(markerGeo, markerMat);
        marker.position.copy(pos);

        // Halo ring
        const ringGeo = new THREE.RingGeometry(0.08, 0.13, 16);
        const ringMat = new THREE.MeshBasicMaterial({ color: color, side: THREE.DoubleSide, transparent: true, opacity: 0.6 });
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.position.copy(pos.clone().multiplyScalar(1.01));
        ring.lookAt(new THREE.Vector3(0, 0, 0));

        const group = new THREE.Group();
        group.add(marker);
        group.add(ring);
        group.userData = p;

        earthObject.add(group);
        hotspotObjects.push(group);
    });

    globeScene.add(globeGroup);
    globeCamera.position.z = 5;

    // Raycast click
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();

    container.addEventListener('click', (event) => {
        const rect = globeRenderer.domElement.getBoundingClientRect();
        mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

        raycaster.setFromCamera(mouse, globeCamera);
        const intersects = raycaster.intersectObjects(earthObject.children, true);

        if (intersects.length > 0) {
            let selectedNode = intersects[0].object;
            while (selectedNode.parent && !selectedNode.userData.title) {
                selectedNode = selectedNode.parent;
            }
            if (selectedNode.userData.title) {
                openGlobePopover(selectedNode.userData);
            }
        }
    });

    function animateGlobe() {
        requestAnimationFrame(animateGlobe);
        earthObject.rotation.y += 0.0025;
        
        const time = Date.now() * 0.005;
        hotspotObjects.forEach(h => {
            h.children[1].scale.set(1 + Math.sin(time) * 0.2, 1 + Math.sin(time) * 0.2, 1);
        });

        globeRenderer.render(globeScene, globeCamera);
    }
    animateGlobe();
}

// ---------------------------------------------------------------------------
// 5. Globe Popover Interactions & Dossier Feeds
// ---------------------------------------------------------------------------
function openGlobePopover(data) {
    activeHotspotData = data;
    const popover = document.getElementById('globe-popover');
    const title = document.getElementById('popover-title');
    const desc = document.getElementById('popover-desc');
    const risk = document.getElementById('popover-risk');
    
    title.textContent = data.title;
    desc.textContent = data.desc;
    risk.textContent = data.risk;

    if (data.risk === 'CRITICAL') {
        risk.className = "px-2 py-0.5 rounded text-[10px] font-bold font-mono border border-error text-error bg-error/10";
    } else if (data.risk === 'SUSPECT') {
        risk.className = "px-2 py-0.5 rounded text-[10px] font-bold font-mono border border-secondary text-secondary bg-secondary/10";
    } else {
        risk.className = "px-2 py-0.5 rounded text-[10px] font-bold font-mono border border-primary text-primary bg-primary/10";
    }

    popover.classList.remove('hidden', 'scale-90', 'opacity-0');
    popover.classList.add('scale-100', 'opacity-100');
}

function closeGlobePopover() {
    const popover = document.getElementById('globe-popover');
    popover.classList.add('hidden', 'scale-90', 'opacity-0');
}

function queryDossierFromPopover() {
    if (activeHotspotData) {
        activeCountry = activeHotspotData.title;
        document.getElementById('active-country-lbl').textContent = activeCountry;
        loadDossier(activeCountry);
        closeGlobePopover();
    }
}

async function loadDossier(country) {
    const container = document.getElementById('dossier-items');
    container.innerHTML = `<div class="text-center py-12 text-xs font-mono text-on-surface-variant animate-pulse">SYNCHRONIZING FEED FOR ${country.toUpperCase()}...</div>`;

    try {
        const response = await fetch(`/api/news?country=${encodeURIComponent(country)}`);
        const articles = await response.json();

        if (articles.length === 0) {
            container.innerHTML = `<div class="text-center py-12 text-xs font-mono text-outline">NO LIVE SIGNALS FROM THIS REGION</div>`;
            return;
        }

        container.innerHTML = '';
        articles.forEach((art, idx) => {
            const card = document.createElement('div');
            card.className = "bg-surface-container-low border border-outline-variant p-4 rounded-xl space-y-3 transition-all hover:border-primary duration-200";
            card.innerHTML = `
                <h4 class="font-bold text-sm text-primary line-clamp-2">${art.title}</h4>
                <p class="text-xs text-on-surface-variant line-clamp-3">${art.description || 'No description summary available.'}</p>
                <div class="flex justify-between items-center pt-2">
                    <span class="font-mono text-[9px] text-outline">SOURCE: ${art.source.toUpperCase()}</span>
                    <button onclick="analyzeDirectText('${art.title.replace(/'/g, "\\'")} ${art.description.replace(/'/g, "\\'")}')" class="py-1 px-3 bg-secondary/10 hover:bg-secondary/20 border border-secondary text-secondary font-mono text-[10px] rounded transition-all">
                        RUN AUDIT
                    </button>
                </div>
            `;
            container.appendChild(card);
        });
    } catch (err) {
        container.innerHTML = `<div class="text-center py-12 text-xs font-mono text-error">FEED CONNECTION ERROR</div>`;
    }
}

// ---------------------------------------------------------------------------
// 6. Verification Analyzer Engine (Dashboard)
// ---------------------------------------------------------------------------
let isAnalyzing = false;

function analyzeDirectText(text) {
    switchScreen('dashboard');
    document.getElementById('news-text-input').value = text;
    runDeepScan();
}

async function runDeepScan() {
    const textInput = document.getElementById('news-text-input').value.trim();
    if (!textInput) {
        alert('Please paste or select some text to scan.');
        return;
    }

    if (isAnalyzing) return;

    isAnalyzing = true;
    const btn = document.getElementById('scan-btn');
    const icon = document.getElementById('scan-icon');
    const status = document.getElementById('scan-status');
    const wrapper = document.getElementById('editor-wrapper');
    const report = document.getElementById('analysis-report');

    btn.disabled = true;
    btn.classList.add('opacity-50', 'cursor-wait');
    icon.classList.add('animate-spin');
    wrapper.classList.add('scanning');
    status.textContent = 'Ingesting narrative data...';
    report.classList.add('hidden');

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: "User Input", content: textInput })
        });
        const dossier = await response.json();

        setTimeout(() => {
            // Render explanation reason based on fake vs real
            const reportExpl = document.getElementById('report-explanation-lbl');
            const explBox = document.getElementById('dashboard-explanation-box');
            const trueBox = document.getElementById('side-true-factors-box');
            const trueExpl = document.getElementById('side-true-factors-lbl');

            const isReal = dossier.label === 'REAL' || dossier.label === 'VERIFIED';

            if (isReal) {
                if (explBox) explBox.style.display = 'none';
                if (trueBox && trueExpl) {
                    trueBox.style.display = 'block';
                    trueExpl.textContent = dossier.explanation || "Verification shows content is aligned with credible factual sources.";
                }
            } else {
                if (trueBox) trueBox.style.display = 'none';
                if (explBox && reportExpl) {
                    explBox.style.display = 'block';
                    reportExpl.textContent = dossier.explanation || "Linguistic markers and source checks indicate a high probability of fabricated claims.";
                    explBox.className = "p-4 rounded-xl border border-error/35 bg-error/5 flex flex-col gap-2 transition-all";
                    reportExpl.className = "text-sm text-error font-medium leading-relaxed";
                }
            }

            // Render text snippet
            document.getElementById('report-text-summary').textContent = textInput.substring(0, 180) + '...';
            
            // Render claims list
            const claimsContainer = document.getElementById('report-claims');
            claimsContainer.innerHTML = '';
            dossier.claims.forEach(c => {
                const item = document.createElement('div');
                item.className = "flex justify-between items-start text-xs border-b border-outline-variant/30 pb-2";
                item.innerHTML = `
                    <span class="font-mono text-outline pr-4">${c.id}</span>
                    <span class="flex-grow text-on-surface-variant">${c.text}</span>
                    <span class="font-mono font-bold text-[10px] pl-4 ${c.color}">${c.status}</span>
                `;
                claimsContainer.appendChild(item);
            });

            // Adjust result visual badge
            const badge = document.getElementById('report-badge');
            if (dossier.label === 'REAL') {
                badge.className = "badge-verified text-sm mb-4";
                badge.innerHTML = `<span class="material-symbols-outlined text-[16px]">check_circle</span> VERIFIED ARTICLE`;
            } else {
                badge.className = "badge-deceptive text-sm mb-4";
                badge.innerHTML = `<span class="material-symbols-outlined text-[16px]">warning</span> DECEPTIVE CONTENT`;
            }

            // Animate confidence rating
            document.getElementById('report-confidence-lbl').textContent = `${dossier.confidence}%`;
            document.getElementById('report-confidence-bar').style.width = `${dossier.confidence}%`;

            // Adjust metrics
            document.getElementById('metric-botnet').textContent = `${dossier.metrics.botnet_risk}%`;
            document.getElementById('metric-bias').textContent = `${dossier.metrics.linguistic_bias}%`;

            prependRecentScan(textInput, dossier.label, dossier.confidence);

            isAnalyzing = false;
            btn.disabled = false;
            btn.classList.remove('opacity-50', 'cursor-wait');
            icon.classList.remove('animate-spin');
            wrapper.classList.remove('scanning');
            status.textContent = 'Dossier report synchronized.';
            report.classList.remove('hidden');
        }, 1500);

    } catch (err) {
        isAnalyzing = false;
        btn.disabled = false;
        btn.classList.remove('opacity-50', 'cursor-wait');
        icon.classList.remove('animate-spin');
        wrapper.classList.remove('scanning');
        status.textContent = 'Error: Connection loss.';
        alert('Could not establish analysis handshake.');
    }
}

function prependRecentScan(text, label, confidence) {
    const container = document.getElementById('scans-grid');
    if (!container) return;

    const docId = `${Math.floor(Math.random() * 8999) + 1000}-${['X', 'Y', 'A', 'B'][Math.floor(Math.random() * 4)]}`;
    const badge_class = label === 'REAL' || label === 'VERIFIED' ? 'badge-verified' : 'badge-deceptive';
    const badge_icon = label === 'REAL' || label === 'VERIFIED' ? 'check_circle' : 'warning';
    const bar_color = label === 'REAL' || label === 'VERIFIED' ? '#43ecdb' : '#ffb4ab';
    const clean_lbl = label === 'REAL' || label === 'VERIFIED' ? 'VERIFIED' : 'DECEPTIVE';

    const card = document.createElement('div');
    card.className = "bg-surface-container-low border border-outline-variant p-4 hover:border-secondary transition-all rounded-lg";
    card.innerHTML = `
        <div class="flex justify-between items-start mb-4">
            <div class="flex items-center gap-2">
                <span class="material-symbols-outlined" style="color:${bar_color}; font-size:16px;">inventory_2</span>
                <span class="font-mono text-xs text-on-surface-variant">DOC_ID: ${docId}</span>
            </div>
            <span class="font-mono text-xs text-on-surface-variant">JUST NOW</span>
        </div>
        <h3 class="font-semibold text-sm mb-4 line-clamp-2">${text.substring(0, 70)}...</h3>
        <div class="flex items-center justify-between">
            <div class="${badge_class}">
                <span class="material-symbols-outlined text-[12px]">${badge_icon}</span>
                ${clean_lbl}
            </div>
            <div class="w-16 h-1 bg-surface-container-highest rounded-full overflow-hidden">
                <div style="width:${confidence}%; height:100%; background-color:${bar_color};"></div>
            </div>
        </div>
    `;

    container.insertBefore(card, container.firstChild);
    
    // Update logged count
    const currentCount = container.children.length;
    document.getElementById('scans-count-lbl').textContent = `LOGGED ENTRIES: ${currentCount + 121}`;
}

// ---------------------------------------------------------------------------
// 7. Init Scripts & Terminal Daemon
// ---------------------------------------------------------------------------
window.onload = () => {
    initProfile();
    initLogoAnimation();
    initGlobeAnimation();
    
    // Preload dummy scans
    const initialScans = [
        { doc_id: "8821-X", time: "OCT 24, 14:22", text: "Potential market manipulation detected in latest tech sector report...", label: "VERIFIED", conf: 92 },
        { doc_id: "9902-A", time: "OCT 24, 11:05", text: "Emergency health advisory regarding unidentified water contaminants in urban...", label: "DECEPTIVE", conf: 14 },
        { doc_id: "7712-B", time: "OCT 23, 18:45", text: "New legislation proposed for renewable energy incentives across EU territories...", label: "VERIFIED", conf: 88 }
    ];

    const grid = document.getElementById('scans-grid');
    if (grid) {
        grid.innerHTML = '';
        initialScans.forEach(s => {
            prependRecentScan(s.text, s.label, s.conf);
        });
    }

    // Simulated scan counter ticking for immersion
    const mapScanCount = document.getElementById('map-scan-count');
    setInterval(() => {
        if (mapScanCount) {
            let current = parseInt(mapScanCount.textContent.replace(/,/g, ''));
            current += Math.floor(Math.random() * 4);
            mapScanCount.textContent = current.toLocaleString();
        }
    }, 2000);

    // Profile terminal logs stream
    setInterval(() => {
        const logs = [
            "PING: DECENTRALIZED_MESH_09 RESPONSE 4ms",
            "ENCRYPTION KEY ROTATION IN PROCESS...",
            "MONITORING NODE 72: NO ANOMALIES LOGGED",
            "LEVEL 4 CLEARANCE HANDSHAKE SECURE",
            "ROTATING CIPHER BLOCK CHAINS..."
        ];
        appendTerminalLog(logs[Math.floor(Math.random() * logs.length)]);
    }, 6000);
};

function setEditAvatarPreset(url) {
    const editAvatarInput = document.getElementById('edit-avatar');
    if (editAvatarInput) {
        editAvatarInput.value = url;
    }
}
