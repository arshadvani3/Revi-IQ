const ICONS: Record<string, string> = {
  Tacos: "🌮",
  Burritos: "🌯",
  Sides: "🍟",
  Drinks: "🥤",
  Dessert: "🍮",
  "Milk Tea": "🧋",
  Latte: "☕",
  "Fruit Tea": "🍵",
  Slush: "🧊",
  Toppings: "✨",
  Burgers: "🍔",
  Sandwiches: "🥪",
  Shakes: "🥤",
  Bowls: "🥗",
  Coffee: "☕",
  Tea: "🍵",
  Pastry: "🥐",
};

export function CategoryIcon({ category }: { category: string }) {
  return (
    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-revi-coral/10 text-lg">
      {ICONS[category] ?? "🍽️"}
    </div>
  );
}
