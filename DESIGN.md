# VogueVector UI Design System Guidelines

## Core Aesthetics
The goal is to create a dynamic, premium, and visually stunning web application. VogueVector solves "choice paralysis", so the UI must be clean, structured, and modern, avoiding visual clutter.

## Technology
- **Framework**: Next.js (App Router)
- **Styling**: Tailwind CSS & Framer Motion (for animations)
- **Icons**: Lucide React

## 1. Color Palette
We will adopt a sophisticated dark-mode-first aesthetic with neo-glassmorphism elements.

- **Background**: `#0F0F13` (Deep Matte Black)
- **Surface/Cards**: `#1A1A24` (Slightly elevated dark gray)
- **Primary Accent**: `#E2E8F0` (Crisp Off-White for Primary Text)
- **Secondary Accent**: `#94A3B8` (Muted Blue-Gray for Secondary Info)
- **Brand Highlights**: 
  - Vivid Violet: `#8B5CF6` (For primary buttons, selections, CTA)
  - Neon Cyan: `#06B6D4` (For "Best Value" badges, subtle gradients)
  - Rose Pink: `#F43F5E` (For discounts, alerts)

## 2. Typography
- **Primary Font**: `Inter` or `Outfit`
  - Body Text: Weight 400
  - Headings: Weight 600 or 700 with slight letter-spacing (uppercase tracking)

## 3. UI Components & Patterns

### A. Product Cards
- Smooth rounded corners (`rounded-2xl`).
- High-quality image filling the top half.
- Glassmorphic overlay on hover (backdrop-blur).
- Quick transition effects (`transition-all duration-300`).
- Subtle glow when highlighted (`hover:shadow-[0_0_20px_rgba(139,92,246,0.3)]`).

### B. Comparison Engine
- A sleek multi-column layout.
- Highlight the "Winner" column with a glowing border.
- Progress bars or radial circles for scoring (Value for Money index).

### C. Digital Closet
- Interactive masonry grid layout.
- Simple drag-and-drop animations if applicable.

## 4. Micro-Animations
- **Hover**: Cards scale up by 2% (`hover:scale-[1.02]`).
- **Load**: Staggered fade-up effects when loading search results.
- **Buttons**: Ripple effect or subtle color shift on active states.

Never settle for basic raw HTML styles. Ensure gradients (`bg-gradient-to-r from-purple-500 to-cyan-500`) and modern techniques are prevalent.