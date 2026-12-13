# LabelMap

A lightweight labeling extension for the Nemo file manager (Linux Mint).

## Install
    cd LabelMap
    chmod +x install.sh uninstall.sh
    ./install.sh

## Usage
- Select files/folders -> `Ctrl+Shift+A` -> press a letter/digit -> label added
- Select files/folders -> `Ctrl+Shift+Q` -> press a letter/digit -> label removed
- Also available from the right-click menu: **LabelMap**

## Database
SQLite file: `~/.local/Sinox API/nemo-python/extensions/LabelMap/labelmap.db`
- Table `labels`: list of all labels
- Table `label_<X>`: all paths having label X

## Uninstall
    ./uninstall.sh