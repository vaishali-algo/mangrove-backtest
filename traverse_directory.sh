#!/bin/bash

# Usage: ./script.sh [directory] [output_file]
# Defaults to current directory and output.txt

DIR="${1:-.}"
OUTPUT="${2:-reference_context.txt}"

FILES="backtest-demo.py,llm-demo.py,llm.py,q_agent.py,requirements.txt,account_manager.py,risk_manager.py,trade_manager.py,order.py,position.py,routes.py,services.py,strategy.py,llm.py,q_agent.py,registry.py,strategy_schema.json,example_strategy.py,example_strategy.json"
DIRS="domains,services"

# Make absolute paths
abs_dir=$(cd "$DIR" && pwd)
abs_output=$(cd "$(dirname "$OUTPUT")" && pwd)/$(basename "$OUTPUT")

# Create tree output
make_tree() {
  tree "$abs_dir" --gitignore -I "*test*" -I "*.pyc" -I "*.egg*" -I "tmp" -I "__pycache__" -I "*log*" -I "*.csv"
}

# Clear the output file if it exists
> "$abs_output"

# Output the tree structure
{
    echo "<Tree structure>"
    make_tree
    echo ""
    echo "**********************************"
    echo ""
} >> "$abs_output"

# Parse FILES and DIRS
IFS=',' read -r -a file_array <<< "$FILES"
IFS=',' read -r -a dir_array <<< "$DIRS"

# Collect files from FILES and DIRS
all_matches=""

# Add individual files
for f in "${file_array[@]}"; do
    found=$(find "$abs_dir" -type f -name "$f" 2>/dev/null)
    if [ -n "$found" ]; then
        all_matches="${all_matches}"$'\n'"$found"
    fi
done

# Add all files under the specified directories
for d in "${dir_array[@]}"; do
    found=$(find "$abs_dir/$d" -type f 2>/dev/null)
    if [ -n "$found" ]; then
        all_matches="${all_matches}"$'\n'"$found"
    fi
done

# Deduplicate
unique_files=$(echo "$all_matches" | sort | uniq)

# Output file content
echo "$unique_files" | while read -r file; do
    [ -z "$file" ] && continue  # skip empty lines
    folder=$(dirname "$file")
    filename=$(basename "$file")

    {
        echo "$folder"
        echo "************************"
        echo "$filename"
        echo "***************"
        echo ""
        sed $'s/\xC2\xA0/ /g' "$file"
        echo ""
        echo "###########"
        echo ""
    } >> "$abs_output"
done

# Final separators
{
    echo "######################"
    echo "######################"
} >> "$abs_output"
