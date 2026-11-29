.. SPDX-FileCopyrightText: 2024 sinianluoye
.. SPDX-FileCopyrightText: 2026 ExploreMaths
.. SPDX-License-Identifier: MIT

Algorithm
=========

.. automodule:: manim_extensions.algorithm

.. vendored-status:: sinianluoye/manim-algorithm

**Original author:** `sinianluoye <https://github.com/sinianluoye>`_

**Source repository:** `GitHub <https://github.com/sinianluoye/manim-algorithm>`_

**License:** MIT (see the upstream repository for the full license text)

``manim-algorithm`` is a computer-science visualization toolkit for Manim. It
provides algorithmic objects such as nodes, arrays, and queues that can be used
directly in classroom or tutorial scenes.

The code is bundled inside ``manim_extensions`` as the
:mod:`~manim_extensions.algorithm` subpackage.


.. inheritance-diagram:: manim_extensions.algorithm.array.Array manim_extensions.algorithm.node.Node manim_extensions.algorithm.node.NodeConfig manim_extensions.algorithm.node.NodeSolt manim_extensions.algorithm.queue.Queue manim_extensions.algorithm.utils.debug.ParagraphLineIndices manim_extensions.algorithm.utils.numpy_helper.NumpyHelper
   :parts: 1
   :private-bases:

Features
--------

- :class:`~manim_extensions.algorithm.node.Node` – node-like visual block for algorithm state display.
- :class:`~manim_extensions.algorithm.array.Array` – array-like structures for indexed values.
- :class:`~manim_extensions.algorithm.queue.Queue` – queue animation helpers and visual containers.
- animation helpers for selection, overwrite, update, and value transitions.

Status
------

The upstream project is still under internal development. It experiments with
Manim encapsulations that make it easier to display algorithms and data
structures, such as linked lists, arrays, and binary trees. It does not yet
accept external code contributions until it reaches a certain scale, though
suggestions and requests are welcome in the upstream repository. The package
targets Manim Community Edition (CE).

Usage
-----

Build an indexed array and animate a change on one slot.

.. manim:: ArrayScene
   :ref_classes: Array manim_extensions.algorithm.node.Node

   from manim import *
   from manim_extensions.algorithm import Array, Node

   class ArrayScene(Scene):
       def construct(self):
           arr = Array([-1, 0, 3], total_width=7)
           self.add(arr)
           self.play(Node.Select(arr[1]))
           self.wait()

Modules
-------

.. autosummary::
   :nosignatures:

   ~array
   ~node
   ~queue
   ~utils

.. toctree::
   :hidden:
   :maxdepth: 1

   array
   node
   queue
   utils/index
