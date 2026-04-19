.. woh_ai_documentation documentation master file, created by Mathis
   TO CREATE AUTOMATICALLY THE API's DOCUMENTATION :
   sphinx-apidoc -o docs/source src/ -f --separate

   TO REBUILD THE DOCUMENTATION EACH TIME A DOCUMENT IS SAVED :
   sphinx-autobuild docs/source docs/_build/html

   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

woh_ai_documentation documentation
==================================

Add your content using ``reStructuredText`` syntax. See the
`reStructuredText <https://www.sphinx-doc.org/en/master/usage/restructuredtext/index.html>`_
documentation for details.

.. toctree::
   :maxdepth: 4
   :caption: More about the project

   more-about/woh
   more-about/environment

.. toctree::
   :maxdepth: 5
   :caption: Usage

   usage/installation
   usage/quickstart
   api

.. toctree::
   :maxdepth: 3
   :caption: Documentation

   modules