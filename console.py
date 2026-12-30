#!/usr/bin/python3
"""This module defines the entry point of the command interpreter.

It defines one class, `HBNBCommand()`, which sub-classes the `cmd.Cmd` class.
This module defines abstractions that allows us to manipulate a powerful
storage system (FileStorage / DB). This abstraction will also allow us to
change the type of storage easily without updating all of our codebase.

It allows us to interactively and non-interactively:
    - create a data model
    - manage (create, update, destroy, etc) objects via a console / interpreter
    - store and persist objects to a file (JSON file)

Typical usage example:

    $ ./console
    (hbnb)

    (hbnb) help
    Documented commands (type help <topic>):
    ========================================
    EOF  create  help  quit

    (hbnb)
    (hbnb) quit
    $
"""
import ast
import cmd
import json
import math
import re
import sys
from models import storage
from models.engine.registry import StorageError, get_classes

current_classes = get_classes()
protected_attrs = ("id", "created_at", "updated_at", "__class__")


class HBNBCommand(cmd.Cmd):
    """The command interpreter.

    This class represents the command interpreter, and the control center
    of this project. It defines function handlers for all commands inputted
    in the console and calls the appropriate storage engine APIs to manipulate
    application data / models.

    It sub-classes Python's `cmd.Cmd` class which provides a simple framework
    for writing line-oriented command interpreters.
    """

    prompt = "(hbnb) "

    def precmd(self, line):
        """Defines instructions to execute before <line> is interpreted.
        """
        if not line:
            return '\n'

        match = re.fullmatch(r"\s*(\w+)\.(\w+)\((.*)\)\s*", line)
        if not match:
            return super().precmd(line)

        class_name, command, arg = match.groups()
        parts = [command, class_name]
        args = split_args(arg)
        if args:
            parts.append(unquote(args[0]))
        if len(args) > 1:
            if args[1].startswith("{"):
                parts.append(args[1])
            else:
                parts.append(unquote(args[1]))
                parts.extend(args[2:3])
        return " ".join(parts)

    def onecmd(self, line):
        """Runs a command, reporting storage problems without crashing.
        """
        try:
            return super().onecmd(line)
        except StorageError as error:
            print("** {} **".format(error))
            try:
                storage.reload()
            except StorageError:
                pass
            return False

    def do_help(self, arg):
        """To get help on a command, type help <topic>.
        """
        return super().do_help(arg)

    def do_EOF(self, line):
        """Inbuilt EOF command to gracefully catch errors.
        """
        print("")
        return True

    def do_quit(self, arg):
        """Quit command to exit the program.
        """
        return True

    def emptyline(self):
        """Override default `empty line + return` behaviour.
        """
        pass

    def do_create(self, arg):
        """Creates a new instance.
        """
        args = arg.split()
        if not validate_classname(args):
            return

        new_obj = current_classes[args[0]]()
        new_obj.save()
        print(new_obj.id)

    def do_show(self, arg):
        """Prints the string representation of an instance.
        """
        args = arg.split()
        if not validate_classname(args, check_id=True):
            return

        instance_objs = storage.all()
        key = "{}.{}".format(args[0], args[1])
        req_instance = instance_objs.get(key, None)
        if req_instance is None:
            print("** no instance found **")
            return
        print(req_instance)

    def do_destroy(self, arg):
        """Deletes an instance based on the class name and id.
        """
        args = arg.split()
        if not validate_classname(args, check_id=True):
            return

        instance_objs = storage.all()
        key = "{}.{}".format(args[0], args[1])
        req_instance = instance_objs.get(key, None)
        if req_instance is None:
            print("** no instance found **")
            return

        storage.delete(req_instance)

    def do_count(self, arg):
        """Prints the number of instances of a class.
        """
        args = arg.split()
        if not validate_classname(args):
            return
        print(len([v for v in storage.all().values()
                   if type(v).__name__ == args[0]]))

    def do_all(self, arg):
        """Prints string representation of all instances.
        """
        args = arg.split()
        all_objs = storage.all()

        if len(args) < 1:
            print(["{}".format(str(v)) for _, v in all_objs.items()])
            return
        if args[0] not in current_classes.keys():
            print("** class doesn't exist **")
            return
        else:
            print(["{}".format(str(v))
                  for _, v in all_objs.items() if type(v).__name__ == args[0]])
            return

    def do_update(self, arg: str):
        """Updates an instance based on the class name and id.
        """
        args = arg.split(maxsplit=3)
        if not validate_classname(args, check_id=True):
            return

        instance_objs = storage.all()
        key = "{}.{}".format(args[0], args[1])
        req_instance = instance_objs.get(key, None)
        if req_instance is None:
            print("** no instance found **")
            return

        payload = arg.split(maxsplit=2)[2:]
        if payload and payload[0].startswith("{"):
            changes = parse_dict(payload[0])
            if changes is None:
                print("** invalid syntax **")
                return
        else:
            if not validate_attrs(args):
                return
            changes = {args[2]: parse_value(args[3])}

        # Check every change first, so that an update is all or nothing.
        for name, value in changes.items():
            if name in protected_attrs:
                print("** {} can't be updated **".format(name))
                return
            try:
                changes[name] = cast_attr(type(req_instance), name, value)
            except (TypeError, ValueError):
                print("** invalid value for {} **".format(name))
                return
        for name, value in changes.items():
            setattr(req_instance, name, value)
        req_instance.save()


def validate_classname(args, check_id=False):
    """Runs checks on args to validate classname entry.
    """
    if len(args) < 1:
        print("** class name missing **")
        return False
    if args[0] not in current_classes.keys():
        print("** class doesn't exist **")
        return False
    if len(args) < 2 and check_id:
        print("** instance id missing **")
        return False
    return True


def validate_attrs(args):
    """Runs checks on args to validate classname attributes and values.
    """
    if len(args) < 3:
        print("** attribute name missing **")
        return False
    if len(args) < 4:
        print("** value missing **")
        return False
    return True


def split_args(text):
    """Splits on the commas that are outside quotes and brackets.
    """
    args, current, quote, depth, escaped = [], "", "", 0, False
    for char in text:
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char in "{[":
            depth += 1
        elif char in "}]":
            depth -= 1
        elif char == "," and depth == 0:
            args.append(current.strip())
            current = ""
            continue
        current += char
    if current.strip() or args:
        args.append(current.strip())
    return args


def unquote(text):
    """Removes the quotes around a word.
    """
    return text.strip("\"'")


def parse_dict(text):
    """Reads a JSON or Python dictionary, or returns None.
    """
    for parser in (json.loads, ast.literal_eval):
        try:
            value = parser(text)
        except (ValueError, SyntaxError):
            continue
        if isinstance(value, dict) and all(
                isinstance(k, str) and k for k in value):
            return value
    return None


def parse_value(text):
    """Reads the value given to `update`.

    A quoted value ends at its closing quote and stays a string. A list
    is read whole, and anything else ends at the first space.
    """
    if text[0] == "[":
        try:
            return json.loads(text)
        except ValueError:
            return text
    quoted = re.match(r"""(["'])((?:\\.|(?!\1).)*)\1""", text)
    if quoted:
        return Quoted(re.sub(r"\\([\"'\\])", r"\1", quoted.group(2)))
    return text.split()[0]


class Quoted(str):
    """A string that was quoted, so it must not become a number."""


def cast_attr(cls, name, value):
    """Casts `value` to the type that the model declares for `name`.

    Raises ValueError or TypeError when the value doesn't fit. Attributes
    that the model doesn't declare get the type they look like.
    """
    if name.startswith("_") or callable(getattr(cls, name, None)):
        raise ValueError(name)
    default = getattr(cls, name, None)
    if isinstance(default, str):
        if isinstance(value, (dict, list)) or value is None:
            raise TypeError(name)
        return str(value)
    if isinstance(default, list):
        if not isinstance(value, list):
            raise TypeError(name)
        return value
    if isinstance(default, (int, float)):
        number = parse_str(str(value))
        if isinstance(number, str) or isinstance(value, bool):
            raise ValueError(name)
        if isinstance(default, float):
            return float(number)
        if number != int(number):
            raise ValueError(name)
        return int(number)
    if isinstance(value, Quoted):
        return str(value)
    return parse_str(value) if isinstance(value, str) else value


def parse_str(arg):
    """Parses `arg` to an `int`, a `float` or a `string`.
    """
    try:
        return int(arg)
    except ValueError:
        pass
    try:
        number = float(arg)
    except ValueError:
        return arg
    return number if math.isfinite(number) else arg


if __name__ == "__main__":
    try:
        storage.all()
    except StorageError as problem:
        sys.exit("** {} **".format(problem))
    HBNBCommand().cmdloop()
