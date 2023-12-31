# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import os
import sys
# sys.path.insert(0, os.path.abspath('./src/QuantPyle/'))
sys.path.insert(0, os.path.abspath('..'))
# sys.path.insert(0, os.path.abspath('../..'))
# sys.path.insert(0, os.path.abspath('../../src'))
# sys.path.insert(0, os.path.abspath('../src/QuantPyle'))

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'QuantPyle'
copyright = '2023, Jonathan Van Blarcum'
author = 'Jonathan Van Blarcum'
release = ''

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

# docstring cheat sheet: https://matplotlib.org/sampledoc/cheatsheet.html

extensions = [
    'sphinx.ext.duration',
    'sphinx.ext.doctest',
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.githubpages'
    # 'sphinx.ext.todo',
    # 'sphinx.ext.imgmath',
    # 'sphinx.ext.viewcode',
    # 'sphinx.ext.graphviz',
    # 'sphinxcontrib.programoutput',
]

autodoc_typehints = "description"
toc_object_entries_show_parents = "hide"
toc_object_entries = False

templates_path = ['_templates']
exclude_patterns = []


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

# html_theme = 'alabaster'
html_theme = 'furo'
html_static_path = ['_static']
# html_logo = 'logo.png'
# html_theme_options = {
#     'logo_only': True,
#     'display_version': True,
# }
