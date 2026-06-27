# KNX Converter

**[⬇️ Download the Latest Release (.exe)](https://github.com/anand-010/knx-project-extractor/releases/download/v1/gui_knxproj_to_knxprod.exe)**

![Application Screenshot](Screenshot%202026-06-27%20100007.png)

KNX Converter is a standalone Python application that allows you to easily convert `.knxproj` project files into `.knxprod` product files. It provides both a command-line interface and a user-friendly Graphical User Interface (GUI).

## Features

- **GUI Interface:** Easily browse and select input files and output directories.
- **Standalone:** No dependencies required if using the pre-compiled executable.
- **Safe Naming:** Automatically cleans device and manufacturer names for the output file.
- **Cross-Platform:** The Python scripts can run on any OS that supports Python and Tkinter.

## Files

- `knxproj_to_knxprod.py`: The core script that can be used from the command line.
- `gui_knxproj_to_knxprod.py`: The GUI application built with `tkinter`.

## How to Use

### Using the Python Script

If you have Python installed, you can run the GUI directly:

```bash
python gui_knxproj_to_knxprod.py
```

Or you can use the command-line script:

```bash
python knxproj_to_knxprod.py <path_to_knxproj_file>
```

### Compiling to a Standalone Executable

If you want to distribute the application as a standalone `.exe` without requiring users to install Python, you can use `PyInstaller`.

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Build the executable:
   ```bash
   pyinstaller --onefile --windowed gui_knxproj_to_knxprod.py
   ```
3. The resulting `.exe` file will be located in the `dist/` directory.

## Requirements

No external dependencies are required to run the scripts from the source. The GUI uses Python's built-in `tkinter` library.

To compile the application, you will need `pyinstaller`.
