import argparse
from image_finder import ImageFinder

def main():
    parser = argparse.ArgumentParser(description='Find similar images in a database')
    parser.add_argument('--database', required=True, help='Path to the directory containing the reference images')
    parser.add_argument('--query', required=True, help='Path to the query image')
    parser.add_argument('--top-k', type=int, default=5, help='Number of similar images to return')
    
    args = parser.parse_args()
    
    # Initialize the image finder
    finder = ImageFinder(args.database)
    
    # Build the database
    print("Building image database...")
    finder.build_database()
    
    # Find similar images
    print(f"\nSearching for images similar to {args.query}")
    results = finder.find_similar_images(args.query, args.top_k)
    
    # Print results
    print("\nResults:")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['image_path']} (Similarity: {result['similarity_score']:.4f})")

if __name__ == "__main__":
    main()
