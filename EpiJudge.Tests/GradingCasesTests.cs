using System.Text.Json;
using EpiJudge.Runner;

namespace EpiJudge.Tests;

public class GradingCasesTests
{
    [Theory]
    [InlineData("int", "2147483647", "2147483647.5", false)]
    [InlineData("float", "1", "1.0000000001", true)]
    [InlineData("array(float)", "[1]", "[1.0000000001]", true)]
    [InlineData("array(tuple(int, float))", "[[1,2]]", "[[1,2.0000000001]]", true)]
    [InlineData("array(tuple(int, float))", "[[1,2]]", "[[1.0000000001,2]]", false)]
    public void NumericalToleranceFollowsDeclaredType(string type, string expected, string actual, bool matches)
    {
        var compare = typeof(SubmissionRunner).GetMethod("EqualValues",
            System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)!;
        var result = compare.Invoke(null, [JsonSerializer.Deserialize<JsonElement>(expected),
            JsonSerializer.Deserialize<JsonElement>(actual), "ordered", type]);
        Assert.Equal(matches, Assert.IsType<bool>(result));
    }

    [Fact]
    public void FullBankHasNonemptyVersionedSuitesAndVisibleRowsBelongToSubmit()
    {
        var root = ProblemCatalog.FindRepositoryRoot(AppContext.BaseDirectory);
        var problems = new ProblemCatalog().Problems;
        Assert.Equal(465, problems.Count);
        var added = 0;
        foreach (var p in problems)
        {
            var submit = ProblemCatalog.LoadTests(root, p.Id, false);
            var run = ProblemCatalog.LoadTests(root, p.Id, true);
            Assert.Equal(GradingCases.Count(p), submit.Count);
            Assert.Equal(GradingCases.Visible(p.Id), run.Count);
            Assert.Equal(3, run.Count);
            Assert.Equal(64, GradingCases.Version(p.Id).Length);
            foreach (var row in run)
            {
                Assert.Contains(submit, item => item.Arguments.Length == row.Arguments.Length &&
                    item.Arguments.Zip(row.Arguments).All(pair => JsonElement.DeepEquals(pair.First,pair.Second)) &&
                    JsonElement.DeepEquals(item.Expected,row.Expected));
            }
            added += submit.Count - p.TestCount;
        }
        Assert.Equal(357, added);
    }

    [Theory]
    [InlineData("count_bits","[-1]","32")]
    [InlineData("count_bits","[-2147483648]","1")]
    [InlineData("parity","[-1]","0")]
    [InlineData("parity","[-9223372036854775808]","1")]
    [InlineData("parity","[9007199254740993]","0")]
    [InlineData("is_string_palindromic","[\"Aa\"]","false")]
    [InlineData("is_string_palindromic","[\"\"]","true")]
    [InlineData("two_sum","[[3],6]","true")]
    [InlineData("two_sum","[[],0]","false")]
    [InlineData("two_sum","[[2147483647],-2]","false")]
    public void PublicOraclesAgreeWithTheActualSubmitSuite(string id, string input, string expected)
    {
        var test = CustomCases.Parse(id, input)!;
        Assert.Equal(expected, test.Expected.GetRawText());
        var root = ProblemCatalog.FindRepositoryRoot(AppContext.BaseDirectory);
        Assert.Contains(ProblemCatalog.LoadTests(root, id, false), row =>
            JsonSerializer.Serialize(row.Arguments) == input && row.Expected.GetRawText() == expected);
    }

    [Theory]
    [InlineData("two_sum","[[3,2],5]")]
    [InlineData("two_sum","[[],true]")]
    [InlineData("blind75_two_sum","[[1,2],3]")]
    [InlineData("count_bits","[2147483648]")]
    [InlineData("count_bits","true")]
    [InlineData("parity","[9223372036854775808]")]
    [InlineData("is_string_palindromic","[null]")]
    public void InvalidCustomInputsAreNotExecuted(string id, string input) =>
        Assert.Null(CustomCases.Parse(id, input));
}
