import React from "react";
import { AppBar, Toolbar, Typography, Box } from "@mui/material";
import DirectionsCarIcon from "@mui/icons-material/DirectionsCar";

export default function Header() {
  return (
    <AppBar position="static" elevation={2}>
      <Toolbar>
        <DirectionsCarIcon sx={{ mr: 1.5 }} />
        <Box>
          <Typography variant="h6" component="div" fontWeight={700} lineHeight={1.2}>
            Vehicle Counting & Tracking
          </Typography>
          <Typography variant="caption" sx={{ opacity: 0.85 }}>
            YOLOv8 Nano — CPU-friendly detection
          </Typography>
        </Box>
      </Toolbar>
    </AppBar>
  );
}
