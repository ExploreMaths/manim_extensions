# SPDX-FileCopyrightText: 2022 Hammad Nasir
# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Contains classes to construct variable."""

from __future__ import annotations
from typing import Any

from manim import Animation, Indicate, Scene, Text

from .m_array import MArrayElement, MobProps


class MVariable(MArrayElement):
    r"""A class that represents a variable.

    .. doc-example-covers: update_index, update_label, update_value

    Parameters
    ----------
    scene
        Specifies the scene where the object is to be rendered.
    value
        Specifies the value of the variable.
    index
        Specifies the index of the variable.
    label
        Specifies the label of the variable.
    mob_square_args
        Arguments for :class:`~manim.mobject.geometry.polygram.Square` that represents the variable body.
    mob_value_args
        Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable value.
    mob_index_args
        Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable index.
    mob_label_args
        Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable label.
    **kwargs
        Forwarded to constructor of the parent.

    Attributes
    ----------
    __value : ``typing.Any``
        The value of the variable.
    __index : ``typing.Union``\[:class:`~str`, :class:`~int`]
        The value of the index.
    __label : :class:`~str`
        The value of the label.

    Examples
    --------
    .. manim:: MVariableScene

       from manim import *
       from manim_extensions.data_structures import MVariable

       class MVariableScene(Scene):
           def construct(self):
               var = MVariable(self, value=0, index="x", label="count")
               var.to_edge(UP)
               self.play(Write(var))
               self.wait(0.5)
               for step in range(1, 4):
                   var.update_value(step)
                   self.wait(0.5)
               var.update_index("y")
               var.update_label("total")
               self.wait(0.5)
               var.scale_to_fit_width(6).move_to(ORIGIN)
               # fade the variable back out so the animation loops seamlessly
               self.play(FadeOut(var))
    """

    def __init__(
        self,
        scene: Scene,
        value: object = "",
        index: str | int = "",
        label: str = "",
        mob_square_args: MobProps = {},
        mob_value_args: MobProps = {},
        mob_index_args: MobProps = {},
        mob_label_args: MobProps = {},
        **kwargs: Any,  # explicit-any-ok: forwarded unchanged through Manim's untyped **kwargs boundary
    ) -> None:

        self.__value: object = value  # explicit-any-ok: heterogeneous dynamic value
        self.__index: str | int = index
        self.__label: str = label

        mob_value_args["text"] = value
        mob_index_args["text"] = index
        mob_label_args["text"] = label

        super().__init__(
            scene=scene,
            mob_square_args=mob_square_args,
            mob_value_args=mob_value_args,
            mob_index_args=mob_index_args,
            mob_label_args=mob_label_args,
            **kwargs,
        )

    def fetch_value(self) -> object:  # explicit-any-ok: heterogeneous dynamic value
        """Fetches the value of the variable.

        Returns
        -------
            The :attr:`~manim_extensions.data_structures.m_variable.MVariable.__value`.
        """

        return self.__value

    def fetch_index(self) -> str | int:
        r"""Fetches the index of the variable.

        Returns
        -------
            The :attr:`~manim_extensions.data_structures.m_variable.MVariable.__index`.
        """

        return self.__index

    def fetch_label(self) -> str:
        """Fetches the label of the variable.

        Returns
        -------
            The :attr:`~manim_extensions.data_structures.m_variable.MVariable.__label`.
        """

        return self.__label

    def update_value(  # explicit-any-ok: Manim style, animation and play kwargs are open-ended
        self,
        value: object,
        mob_value_args: dict[Any, Any] = {},
        update_anim: type[Animation] = Indicate,
        update_anim_args: dict[Any, Any] = {},
        play_anim: bool = True,
        play_anim_args: dict[Any, Any] = {},
    ) -> Text:
        """Updates the value of the variable.

        Parameters
        ----------
        value
            New value to be assigned to the variable.
        mob_value_args
            Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable value.
        update_anim
            Animation to be applied to the updated :class:`~manim.mobject.text.text_mobject.Text`.
        update_anim_args
            Arguments for the update :class:`~manim.animation.animation.Animation`.
        play_anim
            Specifies whether to play the :class:`~manim.animation.animation.Animation`.
        play_anim_args
            Arguments for :meth:`~manim.scene.scene.Scene.play()`.

        Returns
        -------
            Updated :attr:`~manim_extensions.data_structures.m_variable.MVariable.__value`.
        """

        self.__value = value
        mob_value_args["text"] = value
        return self.update_mob_value(
            mob_value_args, update_anim, update_anim_args, play_anim, play_anim_args
        )

    def update_index(  # explicit-any-ok: Manim style, animation and play kwargs are open-ended
        self,
        index: str | int,
        mob_index_args: dict[Any, Any] = {},
        update_anim: type[Animation] = Indicate,
        update_anim_args: dict[Any, Any] = {},
        play_anim: bool = True,
        play_anim_args: dict[Any, Any] = {},
    ) -> Text:
        """Updates the index of the variable.

        Parameters
        ----------
        index
            New index to be assigned to the variable.
        mob_index_args
            Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable index.
        update_anim
            Animation to be applied to the updated :class:`~manim.mobject.text.text_mobject.Text`.
        update_anim_args
            Arguments for the update :class:`~manim.animation.animation.Animation`.
        play_anim
            Specifies whether to play the :class:`~manim.animation.animation.Animation`.
        play_anim_args
            Arguments for :meth:`~manim.scene.scene.Scene.play()`.

        Returns
        -------
            Updated :attr:`~manim_extensions.data_structures.m_variable.MVariable.__index`.
        """

        self.__index = index
        mob_index_args["text"] = index
        return self.update_mob_index(
            mob_index_args, update_anim, update_anim_args, play_anim, play_anim_args
        )

    def update_label(  # explicit-any-ok: Manim style, animation and play kwargs are open-ended
        self,
        label: str,
        mob_label_args: dict[Any, Any] = {},
        update_anim: type[Animation] = Indicate,
        update_anim_args: dict[Any, Any] = {},
        play_anim: bool = True,
        play_anim_args: dict[Any, Any] = {},
    ) -> Text:
        """Updates the label of the variable.

        Parameters
        ----------
        label
            New label to be assigned to the variable.
        mob_label_args
            Arguments for :class:`~manim.mobject.text.text_mobject.Text` that represents the variable label.
        update_anim
            Animation to be applied to the updated :class:`~manim.mobject.text.text_mobject.Text`.
        update_anim_args
            Arguments for the update :class:`~manim.animation.animation.Animation`.
        play_anim
            Specifies whether to play the :class:`~manim.animation.animation.Animation`.
        play_anim_args
            Arguments for :meth:`~manim.scene.scene.Scene.play()`.

        Returns
        -------
            Updated :attr:`~manim_extensions.data_structures.m_variable.MVariable.__label`.
        """

        self.__label = label
        mob_label_args["text"] = label
        return self.update_mob_label(
            mob_label_args, update_anim, update_anim_args, play_anim, play_anim_args
        )
