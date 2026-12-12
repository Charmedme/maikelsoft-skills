# C# language features

The features of C# 12 to 15, the version that each one needs, how to use it, and its traps. All code compiles with SDK 11.0.101 on `net11.0`. The code of C# 12 to 14 also compiles with SDK 10.0.405 on `net10.0`. Union types and closed hierarchies are in `types-and-errors.md`, runtime async is in `async.md`.

## Contents

- Which version has which feature
- C# 15 features
- C# 15 breaking changes
- C# 14 features
- C# 14 breaking changes
- C# 12 and 13 features that agents get wrong
- Adopt in steps

## Which version has which feature

| Feature | C# | Default for |
|---------|----|-------------|
| Primary constructors on classes, collection expressions, `ref readonly` parameters, alias any type | 12 | `net8.0` |
| `params` collections (`params ReadOnlySpan<T>`, `params IEnumerable<T>`), `System.Threading.Lock`, `\e` escape, partial properties and indexers, `field` (preview only) | 13 | `net9.0` |
| `extension` blocks, `field`, null-conditional assignment, `nameof(List<>)`, span conversions, lambda parameter modifiers, partial constructors and events, compound assignment operators | 14 | `net10.0` |
| `union`, `closed`, `with(...)` in collection expressions, extension indexers, labeled `break`/`continue`, non-virtual static interface members on older runtimes | 15 | `net11.0` |

`params` collections came in C# 13, not in C# 14. Collection expression arguments (`with(...)`) came in C# 15, not in C# 14.

## C# 15 features

### Collection expression arguments

`with(...)` as the first element passes arguments to the constructor of the collection.

```csharp
public static class Collections
{
    public static HashSet<string> Codes(IEnumerable<string> codes) =>
        [with(StringComparer.OrdinalIgnoreCase), .. codes];

    public static List<int> WithCapacity(int[] values) => [with(capacity: values.Length * 2), .. values];
}
```

- Use it for a comparer or a capacity. It replaces `new HashSet<string>(comparer) { ... }`.

### Extension indexers

```csharp
public static class ListExtensions
{
    extension(IReadOnlyList<int> list)
    {
        public int this[Index index] => list[index.GetOffset(list.Count)];
    }
}
```

Use an extension indexer only when the index is cheap. An indexer that enumerates a sequence (`ElementAt`) hides an O(n) cost.

### Labeled break and continue

```csharp
public static class Grid
{
    public static int FindRow(int[,] cells, int target)
    {
        var found = -1;
        outer: for (var row = 0; row < cells.GetLength(0); row++)
        {
            for (var column = 0; column < cells.GetLength(1); column++)
            {
                if (cells[row, column] == target)
                {
                    found = row;
                    break outer;
                }
            }
        }

        return found;
    }
}
```

Use it instead of a Boolean flag or `goto` in nested loops. IDE0410 suggests it. Often a separate method with `return` is clearer.

### Not for app code

- Non-virtual static interface members on older runtimes are for libraries that target an older runtime with a newer `LangVersion`. This skill does not set `LangVersion`, so they do not apply.
- Memory safety changes (`unsafe` expressions, the `safe` keyword, pointer types without `unsafe`) need `LangVersion preview`. Do not use them.
- The Roslyn breaking changes list already names C# 16 changes. They do not apply to `net11.0`.

## C# 15 breaking changes

These changes can break code that compiled with C# 14:

| Change | Effect | Fix |
|--------|--------|-----|
| `union` is a keyword | A field or type named `union` does not compile | `@union` |
| `closed` is a keyword | A type named `closed`, or a field of that type, does not compile | `@closed` |
| `with(...)` in a collection expression | In C# 14, `[with(x, y)]` called a method named `with`. In C# 15 it gives constructor arguments. | `@with(x, y)` |
| `(X.Y) when` and `nameof(this.P)` in attributes | The parser reads some forms in a different way | Fix the errors that the build shows |

## C# 14 features

### The field keyword

Use `field` when one accessor needs logic. You do not need a manual backing field.

```csharp
public sealed class Customer(Guid id, string email)
{
    public Guid Id { get; } = id;

    public string Email
    {
        get;
        set => field = value.Trim().ToLowerInvariant();
    } = email.Trim().ToLowerInvariant();
}
```

Trap: in a type that already has a member named `field`, the keyword now binds to the synthesized backing field. The compiler gives CS9258. Write `@field` or `this.field` for the old member, or rename it.

### Null-conditional assignment

```csharp
public static void SetNote(Customer customer, string note) => customer.Address?.Note = note;
```

- The right side runs only when the left side is not null. A method call on the right side does not run when `Address` is null.
- Compound assignment works: `counter?.Value += 1;`.
- `++` and `--` are not allowed.
- Do not use it to hide a bug. When `Address` must exist, a null is an error, not a case to skip.

### Extension blocks

```csharp
public static class StringExtensions
{
    extension(string value)
    {
        public bool IsBlank => string.IsNullOrWhiteSpace(value);
    }

    public static string Truncate(this string value, int maxLength) =>
        value.Length <= maxLength ? value : value[..maxLength];
}
```

- Use a block for extension properties, static extension members, and extension operators.
- Classic `this` methods stay valid and are binary compatible. Do not rewrite them.
- Do not declare a classic method and a block member with the same signature in one class. The compiler reports a duplicate.
- `extension` is now a contextual keyword. A type named `extension` needs `@extension`.

### Implicit span conversions

Arrays convert to `Span<T>` and `ReadOnlySpan<T>` in more places. Methods with span parameters now bind as extension methods on arrays.

Trap: an expression tree that calls `array.Contains(x)` now binds to `MemoryExtensions.Contains`. `Compile(preferInterpretation: true)` then fails at run time. Cast to `IEnumerable<T>` or call `Enumerable.Contains(array, x)`. Some test assertions also become ambiguous. Add a cast.

### Other C# 14 features

- `nameof(List<>)` gives `"List"`. Use it in log messages and exceptions.
- `(text, out result) => int.TryParse(text, out result)`: modifiers on lambda parameters without types.
- Partial constructors and partial events: for source generators. Do not use them in hand-written code.
- User-defined compound assignment (`public void operator +=(int value)`) and `++`/`--`: only for mutable value types where an in-place update saves allocations. Do not add them to records.

## C# 14 breaking changes

These changes can break code that compiled with C# 13:

| Change | Effect | Fix |
|--------|--------|-----|
| `field` is a keyword in accessors | A member named `field` is not used any more (CS9258) | `@field`, or rename |
| `extension` is a contextual keyword | A type named `extension` does not compile | `@extension` |
| Span overload resolution | Expression trees fail with interpretation, some calls become ambiguous | Cast to the non-span type |
| `partial` is accepted on more declarations | A method `partial F()` returning type `partial` changes meaning | `@partial` |

## C# 12 and 13 features that agents get wrong

### Primary constructors

```csharp
public sealed class OrderService(IOrderStore store, TimeProvider time)
{
    public bool IsExpired(Order order, TimeSpan maxAge) => time.GetUtcNow() - order.CreatedAt > maxAge;
}
```

- The parameter is a captured field. It is mutable, not `readonly`.
- Do not copy the parameter into a field and also use the parameter (CS9124). Use one or the other.
- When the type must protect the value against change, assign it to a `private readonly` field and use only the field.
- A positional `record` gives public properties. A primary constructor on a class gives none.

### Collection expressions and params collections

```csharp
public static int[] Merge(int[] first, int[] second) => [.. first, .. second, 0];

public static int Sum(params ReadOnlySpan<int> values)
{
    var sum = 0;
    foreach (var value in values)
    {
        sum += value;
    }

    return sum;
}
```

- `[]` is an empty collection of the target type. It does not allocate for arrays and spans.
- `params ReadOnlySpan<T>` (C# 13) avoids an array allocation on each call.
- `var x = [1, 2];` does not compile: a collection expression needs a target type.

### System.Threading.Lock

Use `private readonly Lock _gate = new();` and `lock (_gate)` for new code on `net9.0` or later. The compiler uses the faster `Lock.EnterScope()`. Do not `await` inside a `lock`. Use `SemaphoreSlim` for async code.

## Adopt in steps

1. New code: `field`, null-conditional assignment, collection expressions with `with(...)`, and primary constructors for dependencies. Also a `union` for a new closed set of results. These have no risk.
2. Only where they make a domain model clearer: extension properties, compound operators.
3. Existing code: change only the lines that the task touches. Do not modernize a whole file for style.
