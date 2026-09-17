#%%
import pandas as pd

def analyze_genres(input_csv="test_normalized.csv", output_csv="genre_counts1.csv"):
    """
    Reads a CSV file, analyzes the genres, and saves the genre counts to a new CSV file.

    Args:
        input_csv (str): The path to the input CSV file.
        output_csv (str): The path to the output CSV file.
    """
    try:
        # Read the CSV file into a pandas DataFrame
        df = pd.read_csv(input_csv)

        # Check if the 'genre' column exists
        if 'normalized_genre' not in df.columns:
            raise ValueError("The input CSV file does not contain a 'genre' column.")

        # Extract the 'genre' column and count the occurrences of each genre
        genre_counts = df['normalized_genre'].value_counts().reset_index()
        genre_counts.columns = ['genre', 'count']  # Rename columns for clarity

        # Save the genre counts to a new CSV file
        genre_counts.to_csv(output_csv, index=False)

        print(f"Genre counts saved to {output_csv}")

    except FileNotFoundError:
        print(f"Error: The file {input_csv} was not found.")
    except ValueError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    analyze_genres()
# %%
