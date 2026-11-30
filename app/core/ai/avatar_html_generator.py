# app/core/ai/avatar_html_generator.py

class AvatarHTMLGenerator:
    """Générateur du Moteur 3D WebGL (Three.js) - Coach Virtuel Néon pour YO ATHLETES."""

    @staticmethod
    def get_avatar_html(knee_angle: float = 88.0, pelvis_stability: float = 95.0, gender: str = "Homme", lang: str = "FR") -> str:
        speech_text = "Coach virtuel prêt. En attente de flux vidéo ou de données biométriques." if lang == "FR" else "Virtual Coach ready. Waiting for video stream or biometric data."
        
        return f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="utf-8">
            <title>YO ATHLETES - Coach Virtuel Néon</title>
            <style>
                * {{ box-sizing: border-box; margin: 0; padding: 0; }}
                html, body {{
                    background-color: #0A0F1D;
                    color: #F8FAFC;
                    font-family: 'Segoe UI', Roboto, sans-serif;
                    width: 100%;
                    height: 100%;
                    overflow: hidden;
                }}
                #canvas-container {{
                    width: 100%;
                    height: 100%;
                    position: absolute;
                    top: 0;
                    left: 0;
                    z-index: 1;
                }}
                .hud-overlay {{
                    position: absolute;
                    top: 15px;
                    left: 15px;
                    right: 15px;
                    z-index: 10;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    gap: 10px;
                    pointer-events: none;
                }}
                .speech-box {{
                    background: rgba(22, 31, 51, 0.95);
                    border: 1px solid #00F0FF;
                    box-shadow: 0 0 20px rgba(0, 240, 255, 0.4);
                    border-radius: 20px;
                    padding: 12px 20px;
                    font-size: 13px;
                    font-weight: 700;
                    color: #F8FAFC;
                    text-align: center;
                    max-width: 90%;
                    backdrop-filter: blur(10px);
                    pointer-events: auto;
                }}
                .bottom-hud {{
                    position: absolute;
                    bottom: 12px;
                    left: 15px;
                    right: 15px;
                    z-index: 10;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    background: rgba(22, 31, 51, 0.9);
                    border: 1px solid #2A3854;
                    border-radius: 12px;
                    padding: 8px 16px;
                    backdrop-filter: blur(8px);
                }}
                .badge-neon {{
                    background: rgba(0, 240, 255, 0.15);
                    color: #00F0FF;
                    border: 1px solid #00F0FF;
                    padding: 4px 10px;
                    border-radius: 6px;
                    font-size: 11px;
                    font-weight: 800;
                }}
                .metrics-label {{
                    font-size: 11px;
                    color: #94A3B8;
                    font-weight: 600;
                }}
                .metrics-val {{
                    color: #00F0FF;
                    font-weight: 800;
                }}
            </style>
            <!-- Import Three.js CDN -->
            <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        </head>
        <body>
            <div id="canvas-container"></div>

            <div class="hud-overlay">
                <div id="speech-box" class="speech-box">"{speech_text}"</div>
            </div>

            <div class="bottom-hud">
                <div>
                    <span class="metrics-label">Angle Genou : </span><span id="lbl-knee" class="metrics-val">{knee_angle}°</span>
                    <span style="margin: 0 8px; color: #2A3854;">|</span>
                    <span class="metrics-label">Stabilité : </span><span id="lbl-stability" class="metrics-val">{pelvis_stability}%</span>
                </div>
                <div id="badge-gender" class="badge-neon">COACH NÉON • {gender.upper()}</div>
            </div>

            <script>
                let scene, camera, renderer;
                let avatarGroup;
                let currentProgress = 0.25;
                let isPlayingSequence = false;
                let currentGender = "{gender}";
                let isInitialized = false;

                function init3D() {{
                    if (isInitialized) return;
                    const container = document.getElementById('canvas-container');
                    if (!container || container.clientWidth === 0 || container.clientHeight === 0) {{
                        // Retente l'initialisation si le conteneur n'est pas encore rendu par Qt
                        setTimeout(init3D, 50);
                        return;
                    }}

                    isInitialized = true;
                    scene = new THREE.Scene();
                    scene.background = new THREE.Color(0x0A0F1D);

                    camera = new THREE.PerspectiveCamera(40, container.clientWidth / container.clientHeight, 0.1, 100);
                    camera.position.set(0, 0.8, 4.5);
                    camera.lookAt(0, 0.75, 0);

                    renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
                    renderer.setSize(container.clientWidth, container.clientHeight);
                    renderer.setPixelRatio(window.devicePixelRatio);
                    container.appendChild(renderer.domElement);

                    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
                    scene.add(ambientLight);

                    const cyanLight = new THREE.DirectionalLight(0x00F0FF, 2.0);
                    cyanLight.position.set(3, 4, 3);
                    scene.add(cyanLight);

                    const redLight = new THREE.DirectionalLight(0xFF0055, 1.5);
                    redLight.position.set(-3, 2, -2);
                    scene.add(redLight);

                    const gridHelper = new THREE.GridHelper(10, 20, 0x00F0FF, 0x2A3854);
                    gridHelper.position.y = -0.75;
                    scene.add(gridHelper);

                    buildCyberNeonAvatar(currentGender);
                    updateAvatarPose(currentProgress);
                    animate();
                }}

                function buildCyberNeonAvatar(gender) {{
                    if (avatarGroup) scene.remove(avatarGroup);
                    avatarGroup = new THREE.Group();

                    const matCyanGlow = new THREE.MeshStandardMaterial({{ 
                        color: 0x00F0FF, 
                        emissive: 0x00F0FF, 
                        emissiveIntensity: 1.0,
                        roughness: 0.1 
                    }});
                    const matRedGlow = new THREE.MeshStandardMaterial({{ 
                        color: 0xFF0055, 
                        emissive: 0xFF0055, 
                        emissiveIntensity: 1.0,
                        roughness: 0.1 
                    }});
                    const matBodyCore = new THREE.MeshStandardMaterial({{ 
                        color: 0x1E293B, 
                        roughness: 0.3, 
                        metalness: 0.8,
                        emissive: 0x0A0F1D,
                        emissiveIntensity: 0.5
                    }});

                    const widthFactor = (gender === "Femme") ? 0.9 : 1.0;

                    // Tête
                    const headGeo = new THREE.SphereGeometry(0.13, 32, 32);
                    const head = new THREE.Mesh(headGeo, matCyanGlow);
                    head.position.set(0, 1.62, 0);
                    avatarGroup.add(head);

                    // Tronc
                    const torsoGeo = new THREE.CylinderGeometry(0.18 * widthFactor, 0.12, 0.60, 16);
                    const torso = new THREE.Mesh(torsoGeo, matBodyCore);
                    torso.position.set(0, 1.15, 0);
                    avatarGroup.add(torso);

                    // Cœur lumineux
                    const coreGeo = new THREE.SphereGeometry(0.06, 16, 16);
                    const core = new THREE.Mesh(coreGeo, matRedGlow);
                    core.position.set(0, 1.18, 0.08);
                    avatarGroup.add(core);

                    // Bras (T-Pose)
                    const armGeo = new THREE.CylinderGeometry(0.035, 0.028, 0.65, 16);
                    
                    const armL = new THREE.Mesh(armGeo, matBodyCore);
                    armL.name = "armL";
                    armL.rotation.z = Math.PI / 2;
                    armL.position.set(-0.52 * widthFactor, 1.35, 0);
                    avatarGroup.add(armL);

                    const armR = new THREE.Mesh(armGeo, matBodyCore);
                    armR.name = "armR";
                    armR.rotation.z = -Math.PI / 2;
                    armR.position.set(0.52 * widthFactor, 1.35, 0);
                    avatarGroup.add(armR);

                    // Mains
                    const handGeo = new THREE.SphereGeometry(0.04, 16, 16);
                    const handL = new THREE.Mesh(handGeo, matCyanGlow);
                    handL.position.set(-0.88 * widthFactor, 1.35, 0);
                    avatarGroup.add(handL);

                    const handR = new THREE.Mesh(handGeo, matCyanGlow);
                    handR.position.set(0.88 * widthFactor, 1.35, 0);
                    avatarGroup.add(handR);

                    // Jambes
                    const legGeo = new THREE.CylinderGeometry(0.048, 0.035, 0.75, 16);
                    const legL = new THREE.Mesh(legGeo, matBodyCore);
                    legL.name = "legL";
                    legL.position.set(-0.12, 0.48, 0);
                    avatarGroup.add(legL);

                    const legR = new THREE.Mesh(legGeo, matBodyCore);
                    legR.name = "legR";
                    legR.position.set(0.12, 0.48, 0);
                    avatarGroup.add(legR);

                    // Pieds
                    const footGeo = new THREE.BoxGeometry(0.07, 0.04, 0.16);
                    const footL = new THREE.Mesh(footGeo, matCyanGlow);
                    footL.position.set(-0.12, 0.06, 0.03);
                    avatarGroup.add(footL);

                    const footR = new THREE.Mesh(footGeo, matCyanGlow);
                    footR.position.set(0.12, 0.06, 0.03);
                    avatarGroup.add(footR);

                    avatarGroup.position.y = -0.75;
                    scene.add(avatarGroup);
                }}

                function updateAvatarPose(progress) {{
                    currentProgress = progress;
                    if (!avatarGroup) return;

                    const rad = progress * Math.PI * 2;
                    const flex = Math.sin(rad);

                    avatarGroup.position.y = -0.75 - Math.abs(flex * 0.1);
                    
                    const legL = avatarGroup.getObjectByName("legL");
                    const legR = avatarGroup.getObjectByName("legR");

                    if (legL && legR) {{
                        legL.rotation.x = flex * 0.35;
                        legR.rotation.x = -flex * 0.35;
                    }}

                    const kneeAngleVal = (85 - flex * 38).toFixed(1);
                    const stabilityVal = (96 - Math.abs(flex) * 4).toFixed(1);

                    document.getElementById('lbl-knee').innerText = kneeAngleVal + "°";
                    document.getElementById('lbl-stability').innerText = stabilityVal + "%";
                }}

                function animate() {{
                    requestAnimationFrame(animate);
                    if (isPlayingSequence && avatarGroup) {{
                        currentProgress = (currentProgress + 0.01) % 1.0;
                        updateAvatarPose(currentProgress);
                    }}
                    renderer.render(scene, camera);
                }}

                window.updateAvatarTimeline = function(value) {{
                    isPlayingSequence = false;
                    updateAvatarPose(value / 100.0);
                }};

                window.updateAvatarGender = function(gender) {{
                    currentGender = gender;
                    buildCyberNeonAvatar(gender);
                    document.getElementById('badge-gender').innerText = "COACH NÉON • " + gender.toUpperCase();
                }};

                window.setAvatarSpeech = function(text) {{
                    const box = document.getElementById('speech-box');
                    if (box) box.innerText = '"' + text + '"';
                    if ('speechSynthesis' in window) {{
                        const utterance = new SpeechSynthesisUtterance(text);
                        utterance.lang = 'fr-FR';
                        utterance.rate = 1.0;
                        window.speechSynthesis.speak(utterance);
                    }}
                }};

                window.executeSocialMovement = function(movementTitle) {{
                    window.setAvatarSpeech("Analyse biomécanique : '" + movementTitle + "'. Simulation active !");
                    isPlayingSequence = true;
                    currentProgress = 0.0;
                }};

                window.addEventListener('resize', () => {{
                    if (!renderer || !camera) return;
                    const container = document.getElementById('canvas-container');
                    if (!container) return;
                    camera.aspect = container.clientWidth / container.clientHeight;
                    camera.updateProjectionMatrix();
                    renderer.setSize(container.clientWidth, container.clientHeight);
                }});

                window.onload = function() {{
                    init3D();
                }};
            </script>
        </body>
        </html>
        """