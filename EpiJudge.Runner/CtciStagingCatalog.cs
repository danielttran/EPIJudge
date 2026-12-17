using System.Text.Json;
using System.Text.RegularExpressions;

namespace EpiJudge.Runner;

// Unpublished authoring entries are explicit inputs to staging audits. They do
// not enter ProblemCatalog, the website library, progress, or draft inventories.
public sealed record CtciStagingLanguage(string Signature, string StarterCode, string SolutionCode,
    string Prefix, string Suffix, string Harness, string Reference);

public sealed record CtciStagingDefinition(string Id, string Ref, string Title, string Description,
    string[] Constraints, string Method, string[][] Params, string Result, string Mutation,
    int TestCount, int Batch, string StagingDirectory, JsonElement Example,
    Dictionary<string, CtciStagingLanguage> Languages)
{
    public CallableCodeDefinition Callable(string language)
    {
        var source = Languages[language];
        var extension = language switch { "csharp" => "cs", "javascript" => "js", "python" => "py", "cpp" => "cpp", _ => "java" };
        var filename = language == "java" && Result == "state" ? Method + ".java" : (language is "csharp" or "java" ? "Solution." : "solution.") + extension;
        CodeReference[] references = string.IsNullOrWhiteSpace(source.Reference) ? [] :
            [new(Batch == 15 ? "Required native-worker synchronization API" : Ref == "10.6" ? "Required bounded record-stream and workspace APIs" : Ref == "13.8" ? "Required independent fair-coin API" : Batch == 13 ? "Required readonly Country API" : Ref == "4.11" ? "Required random-node and uniform-source APIs" : Batch == 4 ? "Required tree-node API" : Batch == 2 ? "Required linked-list node API" : Ref == "17.12" ? "Required mutable BiNode API" : Ref == "17.4" ? "Required bit-only API" : Ref is "17.2" or "17.3" ? "Required uniform index primitive" : Ref == "16.23" ? "Required uniform Rand5 primitive" : Ref == "10.7" ? "Required readonly stream API" : Ref == "10.4" ? "Required Listy API" : "Required state and error APIs", source.Reference, Batch == 15 ? (Ref == "15.4" ? ["ResourceLock", "LockPool"] : Ref == "15.3" ? ["ForkContext"] : Ref == "15.7" ? ["FizzContext"] : ["SyncContext"]) : Ref == "10.6" ? ["LineRecord", "TextFile", "TextWorkspace"] : Ref == "13.8" ? ["FairCoinSource"] : Batch == 13 ? ["Country"] : Ref == "4.11" ? ["RandomNode", "RandomSource"] : Batch == 4 ? (Ref == "4.3" ? ["TreeNode", "DepthLink"] : ["TreeNode"]) : Batch == 2 ? ["LinkedListNode"] : Ref == "17.12" ? ["BiNode"] : Ref == "17.4" ? ["BitArray"] : Ref is "17.2" or "17.3" ? ["RandomSource"] : Ref == "16.23" ? ["Rand5Source"] : Ref == "10.7" ? ["NumberFile"] : Ref == "10.4" ? ["Listy"] : [Method, "BankError", "Animal", "IntStack"])];
        return new(Id, language, filename, source.Signature, source.StarterCode,
            source.SolutionCode, source.Prefix, source.Suffix, references);
    }

    public List<TestCase> Tests(string root, bool examplesOnly, bool fixtures = false)
    {
        var path = Path.Combine(root, "ctci6", StagingDirectory, "cases", Id + ".json");
        if (!fixtures && StagingDirectory == "") return GradingCases.JsonCases(path, Id, examplesOnly, false);
        using var document = JsonDocument.Parse(File.ReadAllText(path));
        var rows = document.RootElement.EnumerateArray().Select(row => new TestCase(
            row.GetProperty("arguments").EnumerateArray().Select(value => value.Clone()).ToArray(),
            row.GetProperty("expected").Clone())).ToList();
        if (rows.Count != TestCount) throw new InvalidOperationException("Staged CtCI case count differs: " + Id);
        return examplesOnly ? rows.Take(1).ToList() : rows;
    }
}

public static class CtciStagingCatalog
{
    public static IReadOnlyList<CtciStagingDefinition> Load(string root)
    {
        var path = Path.Combine(root, "ctci6", "runtime", "catalog.json");
        var rows = JsonSerializer.Deserialize<CtciStagingDefinition[]>(File.ReadAllText(path),
            new JsonSerializerOptions { PropertyNameCaseInsensitive = true })
            ?? throw new InvalidOperationException("Missing staged CtCI definitions.");
        if (rows.Select(row => row.Id).Distinct().Count() != rows.Length)
            throw new InvalidOperationException("Duplicate staged CtCI identity.");
        foreach (var row in rows)
        {
            if (!Regex.IsMatch(row.Ref, @"^[1-9]\d*\.[1-9]\d*$") || row.Id != "ctci6_" + row.Ref.Replace('.', '_') ||
                row.StagingDirectory != (row.Batch switch { 1 => "staged", 2 => "staged02", 3 => "staged03", 4 => "staged04", 5 => "staged05", 7 => "staged07", 8 => "staged08", 10 => "staged10", 13 => "staged13", 15 => "staged15", 16 => "staged16", 17 => "staged17", _ => "" }) || row.Batch is not (1 or 2 or 3 or 4 or 5 or 7 or 8 or 10 or 13 or 15 or 16 or 17) ||
                row.TestCount < 1 || !row.Languages.Keys.ToHashSet().SetEquals(SolutionCatalog.Languages) ||
                row.Example.ValueKind != JsonValueKind.Array || row.Example.GetArrayLength() != 2 ||
                row.Languages.Values.Any(value => new[] { value.Signature, value.StarterCode, value.SolutionCode, value.Harness }.Any(string.IsNullOrWhiteSpace)))
                throw new InvalidOperationException("Invalid staged CtCI definition: " + row.Id);
        }
        return rows;
    }
}
