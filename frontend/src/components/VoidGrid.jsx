import { useRef, useMemo } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';

const VoidGrid = () => {
  const { size } = useThree();
  const gridRef = useRef();
  
  const gridMaterial = useMemo(() => {
    return new THREE.ShaderMaterial({
      transparent: true,
      side: THREE.DoubleSide,
      uniforms: {
        uTime: { value: 0 },
        uColor: { value: new THREE.Color('#3b82f6') },
        uFogNear: { value: 0 },
        uFogFar: { value: 15 },
      },
      vertexShader: `
        varying vec3 vPosition;
        varying vec2 vUv;
        void main() {
          vPosition = position;
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        varying vec3 vPosition;
        varying vec2 vUv;
        uniform float uTime;
        uniform vec3 uColor;
        uniform float uFogNear;
        uniform float uFogFar;

        void main() {
          // Local grid coordinates
          vec2 coord = vPosition.xz * 0.5;
          
          // Grid line intensity
          vec2 grid = abs(fract(coord - 0.5) - 0.5) / fwidth(coord);
          float line = min(grid.x, grid.y);
          float mask = 1.0 - smoothstep(0.0, 0.05, line);

          // Subtle pulse
          float pulse = sin(uTime * 0.5) * 0.1 + 0.9;
          
          // Distance from center for radial fade
          float dist = length(vPosition.xz);
          
          // Fresnel-like effect: brighter when lines are further away or at angles
          // Using a simple radial gradient as a proxy for fresnel on a flat plane
          float fresnel = pow(dist / 20.0, 2.0);
          
          // Fog for depth
          float fog = smoothstep(uFogNear, uFogFar, dist);
          
          vec3 finalColor = uColor * pulse;
          float alpha = mask * (1.0 - fog) * (0.3 + fresnel * 0.7);
          
          // Add a faint glow to the lines
          float glow = (1.0 - smoothstep(0.0, 0.5, line)) * 0.2;
          alpha += glow * (1.0 - fog);

          gl_FragColor = vec4(finalColor, alpha);
        }
      `,
    });
  }, []);

  useFrame((state) => {
    if (gridRef.current) {
      gridRef.current.material.uniforms.uTime.value = state.clock.getElapsedTime();
    }
  });

  return (
    <mesh ref={gridRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, -2, 0]}>
      <planeGeometry args={[100, 100, 100, 100]} />
    </mesh>
  );
};

export default VoidGrid;
