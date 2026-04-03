import React, { useState, useRef, useCallback } from "react";
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Container,
  Divider,
  Grid,
  Paper,
  Stack,
  Typography,
  Alert,
} from "@mui/material";
import CloudUploadIcon from "@mui/icons-material/CloudUpload";
import DirectionsCarIcon from "@mui/icons-material/DirectionsCar";
import TwoWheelerIcon from "@mui/icons-material/TwoWheeler";
import AirportShuttleIcon from "@mui/icons-material/AirportShuttle";
import LocalShippingIcon from "@mui/icons-material/LocalShipping";
import TagIcon from "@mui/icons-material/Tag";
import { detectVehicles } from "../services/vehicleApi";

const CHIP_CONFIG = [
  { key: "car", label: "Cars", icon: <DirectionsCarIcon />, color: "success" },
  { key: "motorcycle", label: "Motorcycles", icon: <TwoWheelerIcon />, color: "warning" },
  { key: "bus", label: "Buses", icon: <AirportShuttleIcon />, color: "error" },
  { key: "truck", label: "Trucks", icon: <LocalShippingIcon />, color: "secondary" },
];

const ACCEPTED = ["image/jpeg", "image/png", "image/bmp", "image/webp"];

export default function DetectPage() {
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);
  const fileRef = useRef(null);

  const handleFile = useCallback((file) => {
    if (!file) return;
    if (!ACCEPTED.includes(file.type)) {
      setError("Unsupported file type. Please upload a JPG, PNG, BMP, or WebP image.");
      return;
    }
    setError(null);
    setResult(null);
    fileRef.current = file;
    setPreview(URL.createObjectURL(file));
  }, []);

  const handleInputChange = (e) => {
    handleFile(e.target.files?.[0]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragging(true);
  };

  const handleDragLeave = () => setDragging(false);

  const handleDetect = async () => {
    if (!fileRef.current) return;
    setLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", fileRef.current);
      const { data } = await detectVehicles(fd);
      setResult(data);
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.response?.data ||
        err.message ||
        "Detection failed. Please try again.";
      setError(typeof msg === "string" ? msg : JSON.stringify(msg));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setPreview(null);
    setResult(null);
    setError(null);
    fileRef.current = null;
    if (inputRef.current) inputRef.current.value = "";
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Grid container spacing={3}>
        {/* Upload panel */}
        <Grid item xs={12} md={5}>
          <Paper elevation={3} sx={{ p: 3, height: "100%" }}>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Upload Image
            </Typography>

            {/* Drop zone */}
            <Box
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onClick={() => inputRef.current?.click()}
              sx={{
                border: "2px dashed",
                borderColor: dragging ? "primary.main" : "grey.400",
                borderRadius: 2,
                p: 4,
                textAlign: "center",
                cursor: "pointer",
                bgcolor: dragging ? "primary.50" : "grey.50",
                transition: "all 0.2s",
                "&:hover": { borderColor: "primary.main", bgcolor: "primary.50" },
                minHeight: 180,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <CloudUploadIcon sx={{ fontSize: 48, color: "primary.main", mb: 1 }} />
              <Typography variant="body1" fontWeight={500}>
                Drag & drop an image here
              </Typography>
              <Typography variant="body2" color="text.secondary" mt={0.5}>
                or click to browse
              </Typography>
              <Typography variant="caption" color="text.disabled" mt={1}>
                JPG, PNG, BMP, WebP supported
              </Typography>
            </Box>

            <input
              ref={inputRef}
              type="file"
              accept="image/jpeg,image/png,image/bmp,image/webp"
              style={{ display: "none" }}
              onChange={handleInputChange}
            />

            {/* Preview thumbnail */}
            {preview && (
              <Box mt={2} textAlign="center">
                <img
                  src={preview}
                  alt="preview"
                  style={{
                    maxWidth: "100%",
                    maxHeight: 220,
                    borderRadius: 8,
                    objectFit: "contain",
                    border: "1px solid #e0e0e0",
                  }}
                />
                <Typography variant="caption" display="block" color="text.secondary" mt={0.5}>
                  {fileRef.current?.name}
                </Typography>
              </Box>
            )}

            {error && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {error}
              </Alert>
            )}

            <Stack direction="row" spacing={1.5} mt={2}>
              <Button
                variant="contained"
                fullWidth
                onClick={handleDetect}
                disabled={!preview || loading}
                startIcon={loading ? <CircularProgress size={18} color="inherit" /> : null}
              >
                {loading ? "Detecting…" : "Detect Vehicles"}
              </Button>
              <Button variant="outlined" onClick={handleReset} disabled={loading}>
                Reset
              </Button>
            </Stack>
          </Paper>
        </Grid>

        {/* Results panel */}
        <Grid item xs={12} md={7}>
          <Paper elevation={3} sx={{ p: 3, minHeight: 300 }}>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Detection Results
            </Typography>

            {!result && !loading && (
              <Box
                display="flex"
                alignItems="center"
                justifyContent="center"
                minHeight={240}
                color="text.disabled"
              >
                <Typography variant="body2">
                  Upload an image and click "Detect Vehicles" to see results.
                </Typography>
              </Box>
            )}

            {loading && (
              <Box display="flex" alignItems="center" justifyContent="center" minHeight={240}>
                <Stack alignItems="center" spacing={2}>
                  <CircularProgress size={48} />
                  <Typography variant="body2" color="text.secondary">
                    Running YOLOv8 detection…
                  </Typography>
                </Stack>
              </Box>
            )}

            {result && !loading && (
              <>
                {/* Count chips */}
                <Stack direction="row" flexWrap="wrap" gap={1.5} mb={2}>
                  {CHIP_CONFIG.map(({ key, label, icon, color }) => (
                    <Chip
                      key={key}
                      icon={icon}
                      label={`${label}: ${result.counts?.[key] ?? 0}`}
                      color={color}
                      variant={result.counts?.[key] > 0 ? "filled" : "outlined"}
                      sx={{ fontWeight: 600, fontSize: "0.85rem" }}
                    />
                  ))}
                  <Chip
                    icon={<TagIcon />}
                    label={`Total: ${result.total ?? 0}`}
                    color="primary"
                    variant="filled"
                    sx={{ fontWeight: 700, fontSize: "0.9rem" }}
                  />
                </Stack>

                <Divider sx={{ mb: 2 }} />

                {/* Annotated image */}
                {result.annotated_image && (
                  <Box textAlign="center">
                    <img
                      src={`data:image/jpeg;base64,${result.annotated_image}`}
                      alt="annotated"
                      style={{
                        maxWidth: "100%",
                        borderRadius: 8,
                        border: "1px solid #e0e0e0",
                        objectFit: "contain",
                      }}
                    />
                    <Typography variant="caption" display="block" color="text.secondary" mt={0.5}>
                      {result.image_width} × {result.image_height} px
                    </Typography>
                  </Box>
                )}
              </>
            )}
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
}
