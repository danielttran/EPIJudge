using System.Numerics;
using System.Text.Json;

namespace EpiJudge.Runner;

public static class CustomCases
{
    // The editor sends raw JSON text to preserve 64-bit literals on the way from JavaScript.
    public static TestCase? Parse(string id, string? text)
    {
        if (text is not { Length: > 0 and <= 12000 }) return null;
        try
        {
            var args = JsonSerializer.Deserialize<JsonElement[]>(text);
            if (args is not { Length: 1 or 2 }) return null;
            object expected;
            switch (id)
            {
                case "count_bits" when args.Length == 1:
                    expected = BitOperations.PopCount(unchecked((uint)args[0].GetInt32()));
                    break;
                case "parity" when args.Length == 1:
                    expected = BitOperations.PopCount(unchecked((ulong)args[0].GetInt64())) % 2;
                    break;
                case "is_string_palindromic" when args.Length == 1:
                    if (args[0].GetString() is not { } s || s.Any(c => c > 127)) return null;
                    expected = s.SequenceEqual(s.Reverse());
                    break;
                case "two_sum" when args.Length == 2:
                    var a = args[0].Deserialize<int[]>();
                    var t = args[1].GetInt32();
                    if (a is null || !a.SequenceEqual(a.Order())) return null;
                    var values = a.Select(x => (long)x).ToHashSet();
                    expected = values.Any(x => values.Contains(t - x));
                    break;
                default: return null;
            }
            var compact = JsonSerializer.Deserialize<JsonElement[]>(JsonSerializer.Serialize(args))!;
            return new(compact, JsonSerializer.SerializeToElement(expected));
        }
        catch (Exception ex) when (ex is JsonException or InvalidOperationException or FormatException)
        {
            return null;
        }
    }
}
