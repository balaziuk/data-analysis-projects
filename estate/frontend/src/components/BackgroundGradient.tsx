import { Box } from "@mui/material";
import { ShaderGradient, ShaderGradientCanvas } from "@shadergradient/react";
import type { ComponentType } from "react";

// Package types omit Framer-export fields present at runtime.
const Gradient = ShaderGradient as ComponentType<Record<string, unknown>>;

/** Fixed full-viewport shader backdrop; pointer-events disabled so UI stays interactive. */
export default function BackgroundGradient() {
  return (
    <Box
      aria-hidden
      sx={{
        position: "fixed",
        inset: 0,
        zIndex: -1,
        pointerEvents: "none",
        overflow: "hidden",
      }}
    >
      <ShaderGradientCanvas
        style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
        pointerEvents="none"
      >
        <Gradient
          animate="on"
          axesHelper="off"
          brightness={1.2}
          cAzimuthAngle={180}
          cDistance={4.09}
          cPolarAngle={90}
          cameraZoom={1}
          color1="#000000"
          color2="#3d5afe"
          color3="#d0bce1"
          destination="onCanvas"
          embedMode="off"
          envPreset="city"
          format="gif"
          fov={45}
          frameRate={10}
          gizmoHelper="hide"
          grain="on"
          lightType="3d"
          pixelDensity={1.2}
          positionX={-1.4}
          positionY={0}
          positionZ={0}
          range="disabled"
          rangeEnd={40}
          rangeStart={0}
          reflection={0.1}
          rotationX={0}
          rotationY={10}
          rotationZ={50}
          shader="defaults"
          type="waterPlane"
          uAmplitude={1}
          uDensity={1.9}
          uFrequency={5.5}
          uSpeed={0.2}
          uStrength={3}
          uTime={0}
          wireframe={false}
        />
      </ShaderGradientCanvas>
      {/* Base wash: keeps animated bright patches from washing out light text */}
      <Box
        sx={{
          position: "absolute",
          inset: 0,
          backgroundColor: "rgba(5,6,10,.55)",
        }}
      />
      <Box
        sx={{
          position: "absolute",
          inset: 0,
          background: "linear-gradient(90deg, rgba(5,6,10,.88) 0%, rgba(5,6,10,.55) 45%, rgba(5,6,10,.35) 75%, rgba(5,6,10,.4) 100%)",
          "@media (max-width: 760px)": {
            background: "linear-gradient(180deg, rgba(5,6,10,.85), rgba(5,6,10,.55))",
          },
        }}
      />
      {/* Extra top band so nav stays readable over bright peaks */}
      <Box
        sx={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 96,
          background: "linear-gradient(180deg, rgba(5,6,10,.65), transparent)",
        }}
      />
    </Box>
  );
}
