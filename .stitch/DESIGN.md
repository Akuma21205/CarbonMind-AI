---
name: CarbonMind AI Design System
colors:
  surface: '#f3faff'
  surface-dim: '#c7dde9'
  surface-bright: '#f3faff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#e6f6ff'
  surface-container: '#dbf1fe'
  surface-container-high: '#d5ecf8'
  surface-container-highest: '#cfe6f2'
  on-surface: '#071e27'
  on-surface-variant: '#40493d'
  inverse-surface: '#1e333c'
  inverse-on-surface: '#dff4ff'
  outline: '#707a6c'
  outline-variant: '#bfcaba'
  surface-tint: '#1b6d24'
  primary: '#0d631b'
  on-primary: '#ffffff'
  primary-container: '#2e7d32'
  on-primary-container: '#cbffc2'
  inverse-primary: '#88d982'
  secondary: '#3c6842'
  on-secondary: '#ffffff'
  secondary-container: '#bdefbe'
  on-secondary-container: '#426e47'
  tertiary: '#51584c'
  on-tertiary: '#ffffff'
  tertiary-container: '#697064'
  on-tertiary-container: '#edf4e5'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#a3f69c'
  primary-fixed-dim: '#88d982'
  on-primary-fixed: '#002204'
  on-primary-fixed-variant: '#005312'
  secondary-fixed: '#bdefbe'
  secondary-fixed-dim: '#a2d3a4'
  on-secondary-fixed: '#002109'
  on-secondary-fixed-variant: '#24502c'
  tertiary-fixed: '#dee5d6'
  tertiary-fixed-dim: '#c2c9bb'
  on-tertiary-fixed: '#171d14'
  on-tertiary-fixed-variant: '#42493e'
  background: '#f3faff'
  on-background: '#071e27'
  surface-variant: '#cfe6f2'
typography:
  display-lg:
    fontFamily: Hanken Grotesk
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Hanken Grotesk
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
  headline-lg-mobile:
    fontFamily: Hanken Grotesk
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  headline-md:
    fontFamily: Hanken Grotesk
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 32px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: 0.05em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  container-max: 1280px
  gutter: 24px
  margin-desktop: 64px
  margin-mobile: 20px
---

## Brand & Style
The design system is rooted in a "Humanistic Sustainability" narrative. It moves away from the alarmist aesthetics of environmentalism toward a calming, high-clarity workspace that fosters mindful decision-making. The style is a hybrid of **Minimalism** and **Modern Corporate**, utilizing expansive white space to reduce cognitive load while maintaining an authoritative, data-driven edge. 

The target audience ranges from eco-conscious consumers to corporate sustainability officers, requiring a UI that feels both approachable and scientifically robust. The emotional response should be one of "Informed Optimism"—clear, professional, and grounded in nature.

## Colors
The palette is derived from forest biomes and mineral textures. 

- **Primary (Forest Green):** Reserved for high-priority actions, primary navigation states, and authoritative typography. 
- **Secondary (Eco Mint):** Used for highlighting data growth, success states, and subtle background accents to soften the interface.
- **Surface (Eco Frost):** A light #F1F8E9 tint is used for page backgrounds to reduce the harshness of pure white, mimicking recycled paper.
- **Neutral:** A slate-grey #455A64 is used for secondary text and borders to ensure high legibility without the jarring contrast of pure black.

## Typography
This design system utilizes **Hanken Grotesk** for headings to provide a sharp, contemporary tech feel. **Inter** handles body copy for maximum cross-platform legibility. 

A unique addition is **JetBrains Mono** for labels and metrics; this monospaced touch reinforces the "AI" and "Data" aspect of the product, making numerical carbon data feel precise and calculated. Headlines should use tight tracking (-0.02em) to appear more impactful, while labels should be slightly tracked out for clarity.

## Layout & Spacing
The layout follows a **fluid-to-fixed grid** hybrid. 
- **Desktop:** 12-column grid with wide 64px margins to emphasize the minimalist "focus" areas. 
- **Tablet:** 8-column grid with 32px margins.
- **Mobile:** 4-column grid with 20px margins.

Spacing follows an 8px base unit. Component internal padding should be generous (typically 16px or 24px) to maintain the "airy" feel required by the brand narrative. Containers and cards should use a 24px gutter to ensure data visualizations have room to breathe.

## Elevation & Depth
Elevation is communicated through **Ambient Shadows** rather than stark borders. Surfaces use a "Layered Earth" approach:
- **Level 0 (Background):** #F1F8E9 (Eco Frost).
- **Level 1 (Cards/Content):** White (#FFFFFF) with a very soft, diffused shadow (Y: 4px, Blur: 20px, Opacity: 4% Black). 
- **Level 2 (Modals/Overlays):** White with a more pronounced shadow (Y: 12px, Blur: 30px, Opacity: 8% Black) to create a clear physical lift.

Avoid using pure black for shadows; instead, use a deep green-tinted grey (#1B2E1D) at very low opacities to keep the shadows "organic."

## Shapes
The shape language is defined by **Rounded** geometry. Consistent with the user's request, the standard corner radius is 16px (1rem). 
- **Standard Components:** 16px (Buttons, Input Fields).
- **Large Containers:** 24px (Cards, Dashboard Sections).
- **Utility:** 8px for smaller nested elements like tags or tooltips.

The goal is to eliminate sharp "synthetic" angles, mirroring the soft curves found in nature.

## Components

### Buttons
- **Primary:** Forest Green background with white text. High-contrast, 16px radius.
- **Secondary:** Eco Mint background with Forest Green text. Used for secondary actions.
- **Ghost:** No background, Forest Green outline (1px) and text.

### Cards
Cards are the primary container for AI insights. They must have a white background, 24px corner radius, and a subtle ambient shadow. Headlines within cards should be "Hanken Grotesk" Medium.

### Input Fields
Inputs use a light #FFFFFF fill with a 1px border of #A5D6A7. On focus, the border thickens to 2px in Forest Green. Use JetBrains Mono for placeholder text to signal data entry.

### Chips & Metrics
Metrics (e.g., "CO2 saved") should be housed in Eco Mint pills with JetBrains Mono text. This creates a "dashboard" look that is easy to scan.

### Icons
Use thin-line (1.5px stroke) icons. Avoid filled icons unless indicating an active navigation state. Icons should be colored in Forest Green to maintain visual weight against the light backgrounds.

### Progress Bars
Use a thick (12px) rounded track. The track background should be Eco Mint at 30% opacity, with the progress indicator in solid Forest Green.
