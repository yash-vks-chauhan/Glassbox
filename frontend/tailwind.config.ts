import type { Config } from "tailwindcss";
import plugin from "tailwindcss/plugin";
import tailwindcssAnimate from "tailwindcss-animate";

const config: Config = {
  darkMode: ["class"],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./src/**/*.{ts,tsx}"],
  theme: {
    container: { center: true, padding: "2rem", screens: { "2xl": "1400px" } },
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: { DEFAULT: "hsl(var(--primary))", foreground: "hsl(var(--primary-foreground))" },
        secondary: { DEFAULT: "hsl(var(--secondary))", foreground: "hsl(var(--secondary-foreground))" },
        destructive: { DEFAULT: "hsl(var(--destructive))", foreground: "hsl(var(--destructive-foreground))" },
        muted: { DEFAULT: "hsl(var(--muted))", foreground: "hsl(var(--muted-foreground))" },
        accent: { DEFAULT: "hsl(var(--accent))", foreground: "hsl(var(--accent-foreground))" },
        popover: { DEFAULT: "hsl(var(--popover))", foreground: "hsl(var(--popover-foreground))" },
        card: { DEFAULT: "hsl(var(--card))", foreground: "hsl(var(--card-foreground))" },
        sidebar: {
          DEFAULT: "hsl(var(--sidebar))",
          foreground: "hsl(var(--sidebar-foreground))",
          primary: "hsl(var(--sidebar-primary))",
          "primary-foreground": "hsl(var(--sidebar-primary-foreground))",
          accent: "hsl(var(--sidebar-accent))",
          "accent-foreground": "hsl(var(--sidebar-accent-foreground))",
          border: "hsl(var(--sidebar-border))",
          ring: "hsl(var(--sidebar-ring))",
        },
        chart: {
          "1": "hsl(var(--chart-1))",
          "2": "hsl(var(--chart-2))",
          "3": "hsl(var(--chart-3))",
          "4": "hsl(var(--chart-4))",
          "5": "hsl(var(--chart-5))",
        },
        grounded: {
          DEFAULT: "hsl(var(--state-grounded))",
          foreground: "hsl(var(--state-grounded-foreground))",
          soft: "hsl(var(--state-grounded-soft))",
          "soft-foreground": "hsl(var(--state-grounded-soft-foreground))",
        },
        flagged: {
          DEFAULT: "hsl(var(--state-flagged))",
          foreground: "hsl(var(--state-flagged-foreground))",
          soft: "hsl(var(--state-flagged-soft))",
          "soft-foreground": "hsl(var(--state-flagged-soft-foreground))",
        },
        refused: {
          DEFAULT: "hsl(var(--state-refused))",
          foreground: "hsl(var(--state-refused-foreground))",
          soft: "hsl(var(--state-refused-soft))",
          "soft-foreground": "hsl(var(--state-refused-soft-foreground))",
        },
        fallback: {
          DEFAULT: "hsl(var(--state-fallback))",
          foreground: "hsl(var(--state-fallback-foreground))",
          soft: "hsl(var(--state-fallback-soft))",
          "soft-foreground": "hsl(var(--state-fallback-soft-foreground))",
        },
      },
      // shadcn components use focus-visible:ring-3; Tailwind 3 has no 3px ring width by default.
      ringWidth: { 3: "3px" },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      fontFamily: {
        heading: ["var(--font-heading)", "var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        // Headings used to be set in a serif; the monochrome theme sets them in Instrument Sans.
        serif: ["var(--font-heading)", "var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },
  plugins: [
    tailwindcssAnimate,
    plugin(({ addUtilities, addVariant }) => {
      addUtilities({
        ".no-scrollbar": {
          "-ms-overflow-style": "none",
          "scrollbar-width": "none",
        },
        ".no-scrollbar::-webkit-scrollbar": {
          display: "none",
        },
      });

      addVariant("data-open", [
        '&[data-state="open"]',
        '&[data-open]:not([data-open="false"])',
      ]);
      addVariant("data-closed", [
        '&[data-state="closed"]',
        '&[data-closed]:not([data-closed="false"])',
      ]);
      addVariant("data-checked", [
        '&[data-state="checked"]',
        '&[data-checked]:not([data-checked="false"])',
      ]);
      addVariant("data-unchecked", [
        '&[data-state="unchecked"]',
        '&[data-unchecked]:not([data-unchecked="false"])',
      ]);
      addVariant("data-selected", '&[data-selected="true"]');
      addVariant("data-disabled", [
        '&[data-disabled="true"]',
        '&[data-disabled]:not([data-disabled="false"])',
      ]);
      addVariant("data-active", [
        '&[data-state="active"]',
        '&[data-active]:not([data-active="false"])',
      ]);
      addVariant("data-horizontal", '&[data-orientation="horizontal"]');
      addVariant("data-vertical", '&[data-orientation="vertical"]');
      addVariant("data-popup-open", [
        '&[data-popup-open]:not([data-popup-open="false"])',
        '&[aria-expanded="true"]',
      ]);
    }),
  ],
};

export default config;
