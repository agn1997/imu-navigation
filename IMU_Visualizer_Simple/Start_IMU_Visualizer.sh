#!/bin/bash
echo "================================================"
echo "          IMU Multi-Algorithm Visualizer"
echo "================================================"
echo ""
echo "Starting application..."
echo "A web browser will open automatically."
echo ""
echo "Keep this terminal open while using the application."
echo "Press Ctrl+C to stop the visualizer."
echo ""

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Run the executable
"$DIR/IMU_Visualizer"

echo ""
echo "Application stopped."
read -p "Press Enter to exit..."
