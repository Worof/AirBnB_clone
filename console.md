# Console documentation

Overview
--------
The console is a custom command-line interface for our Airbnb clone application,
which serves as an administrative tool to handle data models interactively. It
provides functionality to create, update, destroy, and manage objects, as well
as store and persist objects to a JSON file, or to Supabase when the
`SUPABASE_URL` and `SUPABASE_KEY` environment variables are set.

Starting the Console
--------------------
To start the console, navigate to the root directory of the project and execute
the `console.py` script:

    $ ./console.py

Or, if you need to specify the interpreter:

    $ python3 console.py

Command List
------------
- `create` - Creates a new instance of a specified class and prints the `id`.
- `show` - Prints the string representation of an instance based on class name and `id`.
- `destroy` - Deletes an instance based on the class name and `id`.
- `all` - Prints all instances of a class or if no class is specified, all instances of every class.
- `update` - Updates an instance based on the class name and `id` by adding or updating its attributes.
- `count` - Retrieves the number of instances of a certain class.
- `quit` - Exits the console.
- `EOF` - End of file, exits the console.

Usage Examples
--------------
- Create a new `User`:
  create User
- Show a `User` with a specific `id`:
  show User 1234-5678
- Destroy a `Place` with a specific `id`:
  destroy Place 1234-5678
- List all instances of `User`:
  all User
- Update a `User`'s email with a specific `id`:
  update User 1234-5678 email "example@example.com"
- Update several attributes at once:
  User.update("1234-5678", {"first_name": "Ada", "last_name": "L"})
- Count all `Place` instances:
  count Place

Rules for `update`
------------------
- Values get the type that the model declares, so `price_by_night` must be a
  whole number and `first_name` is always text.
- Quote a value that contains spaces. Lists are written as `["id1", "id2"]`.
- `id`, `created_at` and `updated_at` can't be changed.
- Passwords are stored as salted hashes.

Extending the Console
---------------------
The console can be extended with new commands by adding methods to the `HBNBCommand`
class in `console.py`. The new command should be prefixed with `do_`, followed by
the command name. It will be recognized and made available during the next console
session.

Testing the Console
-------------------
Unittests can be found in the `tests/` directory and can
be executed using the standard unittest module:

    $ python3 -m unittest discover tests
