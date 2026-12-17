using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace EpiJudge.Runner;

// Declared counts describe the original collection. Graded counts include the
// reviewed additions. Isolated audit fixtures explicitly opt out of merging.
public static class GradingCases
{
    private sealed record Edge(string Id, JsonElement[] Arguments, JsonElement Expected);
    private sealed record Suite(int Base, string Sha, int[] Run, Edge[] Extra);
    private static readonly Dictionary<string, Suite> Data = Load();

    private static Dictionary<string, Suite> Load()
    {
        using var stream = typeof(GradingCases).Assembly.GetManifestResourceStream("EpiJudge.Runner.grading-cases.json")!;
        return JsonSerializer.Deserialize<Dictionary<string, Suite>>(stream, JsonSerializerOptions.Web)!;
    }

    public static int Count(Problem problem)
    {
        var suite = Data[problem.Id];
        if (suite.Base != problem.TestCount || suite.Base <= 0)
            throw new InvalidDataException($"Incorrect base count for {problem.Id}.");
        return suite.Base + suite.Extra.Length;
    }

    public static int Visible(string id) => Data[id].Run.Length;
    public static string Version(string id)
    {
        var revision = id is "string_integer_interconversion" or "sorted_list_to_bst" or "pivot_list" or "tree_right_sibling" or "uniform_random_number" ? 2 : 1;
        return Hash(revision + ":" + JsonSerializer.Serialize(Data[id]));
    }
    private static string Hash(string s) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(s)));

    private static string Read(string path, string id, bool fixture)
    {
        var source = File.ReadAllText(path).Replace("\r\n", "\n");
        if (!fixture && Hash(source) != Data[id].Sha)
            throw new InvalidDataException($"Corpus changed for {id}. Regenerate grading-cases.json and rebuild.");
        return source;
    }

    private static List<T> Select<T>(List<T> rows, string id, bool run, bool fixture, Func<Edge,T> convert)
    {
        if (rows.Count == 0) throw new InvalidDataException("Empty grading suite.");
        if (fixture) return run ? rows.Take(3).ToList() : rows;
        var suite = Data[id];
        if (rows.Count != suite.Base || suite.Run.Length is < 1 or > 3 || suite.Run.Distinct().Count() != suite.Run.Length)
            throw new InvalidDataException($"Invalid grading suite for {id}.");
        rows.AddRange(suite.Extra.Select(convert));
        return run ? suite.Run.Select(i => rows[i]).ToList() : rows;
    }

    internal static List<TestCase> JsonCases(string path, string id, bool run, bool fixture)
    {
        var rows = JsonSerializer.Deserialize<List<TestCase>>(Read(path, id, fixture), JsonSerializerOptions.Web)!;
        return Select(rows, id, run, fixture, edge => new(edge.Arguments, edge.Expected));
    }

    internal static string[] Tsv(string root, Problem problem, bool run, bool fixture, TestCase? custom = null)
    {
        string Line(JsonElement[] args, JsonElement expected, string key)
        {
            if (args.Length != problem.ArgumentCount) throw new InvalidDataException("Incorrect argument count.");
            var fields = args.Select(a => a.GetRawText()).ToList();
            if (problem.ResultType != "void") fields.Add(expected.GetRawText());
            fields.Add(key);
            return string.Join('\t', fields);
        }
        var source = Read(Path.Combine(root, "test_data", problem.Id + ".tsv"), problem.Id, fixture);
        using var reader = new StringReader(source);
        var header = reader.ReadLine() ?? throw new InvalidDataException("Missing TSV signature.");
        if (custom != null) return [header, Line(custom.Arguments, custom.Expected, "custom")];
        var rows = new List<string>();
        while (reader.ReadLine() is { } row) rows.Add(row);
        return [header, .. Select(rows, problem.Id, run, fixture, e => Line(e.Arguments, e.Expected, e.Id))];
    }
}
