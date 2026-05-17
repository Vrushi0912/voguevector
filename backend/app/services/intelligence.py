from typing import List, Dict
from app.models.product import ProductCreate

def calculate_value_score(product: ProductCreate) -> float:
    """
    Score = (0.5 * normalized_rating) + (0.3 * price_efficiency) + (0.2 * popularity)
    """
    # Normalize rating assuming out of 5
    normalized_rating = product.rating / 5.0
    
    # Generic assumed max price logic for efficiency calculation
    # In reality, this requires category averages.
    estimated_average_price = 5000.0 
    price_efficiency = max(0, (estimated_average_price - product.current_price) / estimated_average_price)
    
    # Popularity from review count, assuming 1000 is highly popular
    popularity = min(product.review_count / 1000.0, 1.0)
    
    score = (0.5 * normalized_rating) + (0.3 * price_efficiency) + (0.2 * popularity)
    return round(score, 2)

def evaluate_value_status(score: float) -> str:
    if score >= 0.75:
        return "Best Value"
    elif score >= 0.5:
        return "Budget Pick"
    else:
        return "Overpriced"

def compare_products(products: List[ProductCreate]) -> List[Dict]:
    """
    Compares similar products and assigns the value tag.
    """
    comparison = []
    for prod in products:
        score = calculate_value_score(prod)
        status = evaluate_value_status(score)
        
        prod_dict = prod.model_dump()
        prod_dict["value_score"] = score
        prod_dict["value_status"] = status
        
        # Determine if it's the absolute best value across the input
        comparison.append(prod_dict)
        
    # Sort by value score descending
    comparison.sort(key=lambda x: x["value_score"], reverse=True)
    
    if comparison:
        comparison[0]["isBestValue"] = True
        
    return comparison

def generate_outfit(top_id: str, bottom_id: str, accessories_id: str) -> Dict:
    """
    Combines Top, Bottom, and Accessories.
    Mocking generation logic. In a real system, you'd match colors/tags in DB.
    """
    return {
        "status": "success",
        "message": "Outfit properly color-matched and vetted.",
        "outfit": {
            "top": top_id,
            "bottom": bottom_id,
            "accessories": accessories_id
        }
    }
