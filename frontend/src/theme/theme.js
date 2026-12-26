
import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    mode: "dark",

    primary: {
      main: "#3B82F6",
      light: "#60A5FA",
      dark: "#2563EB",
    },

    secondary: {
      main: "#8B5CF6",
    },

    background: {
      default: "#09090B",
      paper: "#111114",
    },

    text: {
      primary: "#F4F4F5",
      secondary: "#A1A1AA",
    },

    divider: "#27272A",

    success: {
      main: "#22C55E",
    },

    warning: {
      main: "#F59E0B",
    },

    error: {
      main: "#EF4444",
    },
  },

  typography: {
    fontFamily: [
      "Inter",
      "Segoe UI",
      "Roboto",
      "Arial",
      "sans-serif",
    ].join(","),

    h4: {
      fontWeight: 700,
      letterSpacing: "-0.8px",
    },

    h5: {
      fontWeight: 650,
    },

    h6: {
      fontWeight: 600,
    },

    button: {
      textTransform: "none",
      fontWeight: 600,
    },
  },

  shape: {
    borderRadius: 10,
  },

  components: {
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
          border: "1px solid #27272A",
        },
      },
    },

    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          textTransform: "none",
        },
      },
    },

    MuiCard: {
      styleOverrides: {
        root: {
          backgroundImage: "none",
          border: "1px solid #27272A",
          borderRadius: 12,
          boxShadow: "none",
        },
      },
    },
  },
});

export default theme;
