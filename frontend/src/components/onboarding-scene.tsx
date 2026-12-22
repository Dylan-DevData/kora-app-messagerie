"use client";
import { useEffect, useRef } from "react";
import * as THREE from "three";

export function OnboardingScene() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    } catch {
      return;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    renderer.setClearColor(0x000000, 0);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, canvas.clientWidth / Math.max(canvas.clientHeight, 1), 0.1, 100);
    camera.position.z = 6.1;

    scene.add(new THREE.AmbientLight(0xa8c6e9, 1.4));
    const warmLight = new THREE.PointLight(0xff7427, 42, 12);
    warmLight.position.set(2.8, 1.6, 3.5);
    scene.add(warmLight);
    const coolLight = new THREE.PointLight(0x3d9db8, 24, 10);
    coolLight.position.set(-2.8, -1.4, 2.2);
    scene.add(coolLight);

    const orbit = new THREE.Group();
    orbit.position.set(0.75, 0.12, -0.2);
    scene.add(orbit);
    const coreGeometry = new THREE.IcosahedronGeometry(1.12, 2);
    const core = new THREE.Mesh(coreGeometry, new THREE.MeshPhysicalMaterial({
      color: 0xe9823a,
      emissive: 0x51200a,
      emissiveIntensity: 0.65,
      transparent: true,
      opacity: 0.78,
      metalness: 0.62,
      roughness: 0.24,
      clearcoat: 0.86,
    }));
    orbit.add(core);

    const shell = new THREE.Mesh(coreGeometry, new THREE.MeshBasicMaterial({
      color: 0xffc184,
      wireframe: true,
      transparent: true,
      opacity: 0.3,
    }));
    shell.scale.setScalar(1.015);
    orbit.add(shell);

    const rings: THREE.Mesh[] = [];
    const ringMaterial = new THREE.MeshBasicMaterial({ color: 0xeeb277, transparent: true, opacity: 0.68 });
    const ringConfigs = [
      { radius: 1.78, tube: 0.012, x: 0.7, y: 0.12 },
      { radius: 2.02, tube: 0.008, x: 1.34, y: 0.6 },
      { radius: 1.57, tube: 0.009, x: 1.12, y: 1.1 },
    ];
    ringConfigs.forEach((config) => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(config.radius, config.tube, 8, 150), ringMaterial);
      ring.rotation.set(config.x, config.y, 0.2);
      orbit.add(ring);
      rings.push(ring);
    });

    const nodeGeometry = new THREE.SphereGeometry(0.055, 16, 12);
    const nodeMaterial = new THREE.MeshBasicMaterial({ color: 0xffc077 });
    const nodes: THREE.Mesh[] = [];
    const nodePositions = [
      [-1.8, 0.8, 0.1], [1.65, 1.06, -0.2], [1.82, -0.72, 0.3],
      [-1.55, -1.05, -0.1], [0.1, 1.95, -0.2], [0.2, -1.8, 0.15],
    ];
    nodePositions.forEach(([x, y, z]) => {
      const node = new THREE.Mesh(nodeGeometry, nodeMaterial);
      node.position.set(x, y, z);
      orbit.add(node);
      nodes.push(node);
      const connector = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(x, y, z)]),
        new THREE.LineBasicMaterial({ color: 0x83b2c4, transparent: true, opacity: 0.38 }),
      );
      orbit.add(connector);
    });

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let frame = 0;
    let animationId = 0;
    const render = () => {
      if (!reducedMotion) animationId = window.requestAnimationFrame(render);
      if (!reducedMotion) {
        orbit.rotation.y += 0.0028;
        orbit.rotation.x = Math.sin(frame * 0.004) * 0.075;
        core.rotation.y += 0.004;
        shell.rotation.y -= 0.002;
        rings[0].rotation.z += 0.0015;
        rings[1].rotation.z -= 0.001;
        nodes.forEach((node, index) => {
          node.scale.setScalar(0.8 + Math.sin(frame * 0.035 + index) * 0.22);
        });
      }
      frame += 1;
      renderer.render(scene, camera);
    };
    render();

    const resize = new ResizeObserver(() => {
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      if (!width || !height) return;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
    });
    resize.observe(canvas);

    return () => {
      window.cancelAnimationFrame(animationId);
      resize.disconnect();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.Line) {
          object.geometry.dispose();
          const materials = Array.isArray(object.material) ? object.material : [object.material];
          materials.forEach((material) => material.dispose());
        }
      });
      renderer.dispose();
    };
  }, []);

  return <canvas className="onboarding-three" aria-hidden="true" ref={canvasRef} />;
}
