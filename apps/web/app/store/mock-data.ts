export type StoreProduct = {
  sku: string;
  name: string;
  category: "Kitchen" | "Lighting" | "Textiles" | "Decor";
  price: number;
  compareAtPrice?: number;
  rating: number;
  reviewCount: number;
  stockLabel: string;
  shipsBy: string;
  description: string;
  badge?: string;
  highlights: string[];
  finishes: string[];
  imageUrl: string;
};

export const categories = [
  { name: "Kitchen", description: "Countertop pieces for everyday cooking and hosting." },
  { name: "Lighting", description: "Soft, layered lighting for calm rooms." },
  { name: "Textiles", description: "Natural fabrics with clean, understated color." },
  { name: "Decor", description: "Functional accents for shelves, tables, and entryways." }
] as const;

export const products: StoreProduct[] = [
  {
    sku: "LUMA-BOARD-OAK",
    name: "Oak Serving Board",
    category: "Kitchen",
    price: 78,
    compareAtPrice: 96,
    rating: 4.8,
    reviewCount: 214,
    stockLabel: "In stock",
    shipsBy: "Ships tomorrow",
    badge: "Best seller",
    description: "Solid oak serving board sized for weekend brunch, aperitivo, and everyday prep.",
    highlights: ["Food-safe finish", "Rounded edge profile", "Made for daily use"],
    finishes: ["Natural Oak"],
    imageUrl:
      "https://images.unsplash.com/photo-1517705008128-361805f42e86?auto=format&fit=crop&w=1200&q=80"
  },
  {
    sku: "LUMA-LAMP-LINE",
    name: "Line Table Lamp",
    category: "Lighting",
    price: 124,
    compareAtPrice: 149,
    rating: 4.7,
    reviewCount: 168,
    stockLabel: "Low stock",
    shipsBy: "Ships in 24 h",
    badge: "New",
    description: "A soft-glow table lamp with linen shade and warm brass base for bedside or lounge spaces.",
    highlights: ["Warm 2700K bulb included", "Dimmer switch", "Compact footprint"],
    finishes: ["Sand", "Stone"],
    imageUrl:
      "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=1200&q=80"
  },
  {
    sku: "LUMA-THROW-MIST",
    name: "Mist Woven Throw",
    category: "Textiles",
    price: 86,
    rating: 4.9,
    reviewCount: 139,
    stockLabel: "In stock",
    shipsBy: "Ships today",
    description: "A lightweight woven throw in brushed cotton for sofas, reading corners, and guest rooms.",
    highlights: ["Brushed cotton", "Washed finish", "Seasonless weight"],
    finishes: ["Mist", "Clay"],
    imageUrl:
      "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=1200&q=80"
  },
  {
    sku: "LUMA-VASE-ARC",
    name: "Arc Ceramic Vase",
    category: "Decor",
    price: 64,
    rating: 4.6,
    reviewCount: 97,
    stockLabel: "In stock",
    shipsBy: "Ships tomorrow",
    description: "Hand-finished ceramic vase with a quiet matte glaze for open shelving or dining tables.",
    highlights: ["Matte ceramic", "Watertight interior", "Shelf-ready size"],
    finishes: ["Chalk", "Olive"],
    imageUrl:
      "https://images.unsplash.com/photo-1513519245088-0e12902e5a38?auto=format&fit=crop&w=1200&q=80"
  },
  {
    sku: "LUMA-BOWL-STONE",
    name: "Stone Prep Bowl Set",
    category: "Kitchen",
    price: 54,
    rating: 4.7,
    reviewCount: 121,
    stockLabel: "In stock",
    shipsBy: "Ships today",
    description: "Four glazed prep bowls for sauces, salts, and mise en place on busy weeknights.",
    highlights: ["Set of 4", "Dishwasher safe", "Stacking design"],
    finishes: ["Stone"],
    imageUrl:
      "https://images.unsplash.com/photo-1496412705862-e0088f16f791?auto=format&fit=crop&w=1200&q=80"
  },
  {
    sku: "LUMA-CUSHION-DUNE",
    name: "Dune Cushion Cover",
    category: "Textiles",
    price: 42,
    rating: 4.8,
    reviewCount: 156,
    stockLabel: "Few left",
    shipsBy: "Ships in 48 h",
    badge: "Limited run",
    description: "Textured linen cushion cover that softens living rooms without adding visual noise.",
    highlights: ["European linen", "Hidden zipper", "Machine washable"],
    finishes: ["Dune", "Sage"],
    imageUrl:
      "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=1200&q=80"
  }
];
