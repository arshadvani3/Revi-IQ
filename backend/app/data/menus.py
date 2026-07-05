"""Fixed restaurant + menu definitions. Hand-authored so items feel real,
not procedurally generated gibberish. Prices in USD.

dietary_tags on menu items are hand-assigned (not random) so they stay
realistic and inspectable: empty list means no restriction implied, not
"unknown". Tags drawn from {"vegetarian", "contains-nuts", "contains-dairy",
"gluten-free"}.
"""

RESTAURANTS = [
    {
        "id": "taco_truck",
        "name": "El Camion",
        "type": "Taco Truck",
    },
    {
        "id": "boba_shop",
        "name": "Boba Bliss",
        "type": "Boba Shop",
    },
    {
        "id": "burger_joint",
        "name": "Patty Wagon",
        "type": "Burger Joint",
    },
    {
        "id": "poke_bowl",
        "name": "Aloha Bowl Co",
        "type": "Poke Bowl",
    },
    {
        "id": "coffee_cart",
        "name": "Daily Grind",
        "type": "Coffee Cart",
    },
]

# Taste clusters group restaurants by the kind of craving they satisfy, used
# to make synthetic customer visit patterns sparse and taste-clustered
# (most customers visit 1-2 restaurants within one cluster) rather than
# uniformly random across the whole network. This is what makes cross-
# restaurant discovery meaningful: there's a genuine unvisited-but-similar
# restaurant to recommend into.
RESTAURANT_CLUSTERS = {
    "savory": ["taco_truck", "burger_joint"],
    "sweet": ["boba_shop", "coffee_cart"],
    "light": ["poke_bowl"],
}

MENUS = {
    "taco_truck": [
        {"id": "tt_al_pastor", "name": "Al Pastor Taco", "category": "Tacos", "price": 3.75, "dietary_tags": []},
        {"id": "tt_carnitas", "name": "Carnitas Taco", "category": "Tacos", "price": 3.75, "dietary_tags": []},
        {"id": "tt_carne_asada", "name": "Carne Asada Taco", "category": "Tacos", "price": 4.00, "dietary_tags": []},
        {"id": "tt_veggie", "name": "Veggie Taco", "category": "Tacos", "price": 3.25, "dietary_tags": ["vegetarian"]},
        {"id": "tt_burrito", "name": "Carne Asada Burrito", "category": "Burritos", "price": 9.50, "dietary_tags": []},
        {"id": "tt_quesadilla", "name": "Cheese Quesadilla", "category": "Sides", "price": 5.00, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "tt_chips_guac", "name": "Chips & Guac", "category": "Sides", "price": 4.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "tt_elote", "name": "Street Corn (Elote)", "category": "Sides", "price": 4.00, "dietary_tags": ["vegetarian", "contains-dairy", "gluten-free"]},
        {"id": "tt_horchata", "name": "Horchata", "category": "Drinks", "price": 3.50, "dietary_tags": ["vegetarian"]},
        {"id": "tt_jarritos", "name": "Jarritos Soda", "category": "Drinks", "price": 2.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "tt_agua_fresca", "name": "Agua Fresca", "category": "Drinks", "price": 3.00, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "tt_churro", "name": "Churro", "category": "Dessert", "price": 2.50, "dietary_tags": ["vegetarian"]},
    ],
    "boba_shop": [
        {"id": "bb_classic_milk", "name": "Classic Milk Tea", "category": "Milk Tea", "price": 5.25, "dietary_tags": ["contains-dairy"]},
        {"id": "bb_taro", "name": "Taro Milk Tea", "category": "Milk Tea", "price": 5.75, "dietary_tags": ["contains-dairy"]},
        {"id": "bb_brown_sugar", "name": "Brown Sugar Boba", "category": "Milk Tea", "price": 6.00, "dietary_tags": ["contains-dairy"]},
        {"id": "bb_thai", "name": "Thai Milk Tea", "category": "Milk Tea", "price": 5.75, "dietary_tags": ["contains-dairy"]},
        {"id": "bb_matcha_latte", "name": "Matcha Latte", "category": "Latte", "price": 6.25, "dietary_tags": ["contains-dairy"]},
        {"id": "bb_mango_green", "name": "Mango Green Tea", "category": "Fruit Tea", "price": 5.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "bb_lychee", "name": "Lychee Fruit Tea", "category": "Fruit Tea", "price": 5.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "bb_strawberry_slush", "name": "Strawberry Slush", "category": "Slush", "price": 6.00, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "bb_extra_boba", "name": "Extra Boba Pearls", "category": "Toppings", "price": 0.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "bb_pudding", "name": "Egg Pudding Topping", "category": "Toppings", "price": 0.75, "dietary_tags": ["vegetarian"]},
        {"id": "bb_popping_boba", "name": "Popping Boba Topping", "category": "Toppings", "price": 0.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "bb_almond_cookie", "name": "Almond Cookie", "category": "Toppings", "price": 1.25, "dietary_tags": ["vegetarian", "contains-nuts"]},
    ],
    "burger_joint": [
        {"id": "pw_classic", "name": "Classic Burger", "category": "Burgers", "price": 8.50, "dietary_tags": []},
        {"id": "pw_cheese", "name": "Double Cheeseburger", "category": "Burgers", "price": 10.00, "dietary_tags": ["contains-dairy"]},
        {"id": "pw_bacon", "name": "Bacon Burger", "category": "Burgers", "price": 10.50, "dietary_tags": []},
        {"id": "pw_veggie", "name": "Veggie Burger", "category": "Burgers", "price": 9.00, "dietary_tags": ["vegetarian"]},
        {"id": "pw_chicken_sandwich", "name": "Crispy Chicken Sandwich", "category": "Sandwiches", "price": 9.50, "dietary_tags": []},
        {"id": "pw_fries", "name": "French Fries", "category": "Sides", "price": 3.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "pw_onion_rings", "name": "Onion Rings", "category": "Sides", "price": 4.00, "dietary_tags": ["vegetarian"]},
        {"id": "pw_shake", "name": "Chocolate Shake", "category": "Shakes", "price": 5.50, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "pw_shake_vanilla", "name": "Vanilla Shake", "category": "Shakes", "price": 5.50, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "pw_soda", "name": "Fountain Soda", "category": "Drinks", "price": 2.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "pw_side_salad", "name": "Side Salad", "category": "Sides", "price": 4.50, "dietary_tags": ["vegetarian", "gluten-free"]},
    ],
    "poke_bowl": [
        {"id": "ab_ahi_classic", "name": "Classic Ahi Bowl", "category": "Bowls", "price": 12.50, "dietary_tags": ["gluten-free"]},
        {"id": "ab_salmon", "name": "Salmon Bowl", "category": "Bowls", "price": 13.00, "dietary_tags": ["gluten-free"]},
        {"id": "ab_spicy_tuna", "name": "Spicy Tuna Bowl", "category": "Bowls", "price": 13.50, "dietary_tags": ["gluten-free"]},
        {"id": "ab_tofu", "name": "Tofu Bowl", "category": "Bowls", "price": 10.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "ab_shrimp", "name": "Shrimp Bowl", "category": "Bowls", "price": 12.75, "dietary_tags": ["gluten-free"]},
        {"id": "ab_seaweed_salad", "name": "Seaweed Salad", "category": "Sides", "price": 3.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "ab_edamame", "name": "Edamame", "category": "Sides", "price": 3.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "ab_miso_soup", "name": "Miso Soup", "category": "Sides", "price": 3.00, "dietary_tags": ["vegetarian"]},
        {"id": "ab_green_tea", "name": "Iced Green Tea", "category": "Drinks", "price": 2.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "ab_mochi", "name": "Mochi (3pc)", "category": "Dessert", "price": 4.00, "dietary_tags": ["vegetarian", "contains-nuts"]},
    ],
    "coffee_cart": [
        {"id": "dg_drip", "name": "Drip Coffee", "category": "Coffee", "price": 2.75, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "dg_latte", "name": "Latte", "category": "Coffee", "price": 4.50, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_cappuccino", "name": "Cappuccino", "category": "Coffee", "price": 4.25, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_cold_brew", "name": "Cold Brew", "category": "Coffee", "price": 4.00, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "dg_americano", "name": "Americano", "category": "Coffee", "price": 3.50, "dietary_tags": ["vegetarian", "gluten-free"]},
        {"id": "dg_mocha", "name": "Mocha", "category": "Coffee", "price": 4.75, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_chai", "name": "Chai Latte", "category": "Tea", "price": 4.25, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_croissant", "name": "Butter Croissant", "category": "Pastry", "price": 3.75, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_muffin", "name": "Blueberry Muffin", "category": "Pastry", "price": 3.50, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_bagel", "name": "Bagel & Cream Cheese", "category": "Pastry", "price": 4.00, "dietary_tags": ["vegetarian", "contains-dairy"]},
        {"id": "dg_almond_biscotti", "name": "Almond Biscotti", "category": "Pastry", "price": 2.50, "dietary_tags": ["vegetarian", "contains-nuts", "contains-dairy"]},
    ],
}
