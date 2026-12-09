using System.Security.Cryptography;
using System.Text;

namespace NotesApi;


public static class Signals
{
    public static string CacheKey(string input)
    {
        var bytes = MD5.HashData(Encoding.UTF8.GetBytes(input));
        return Convert.ToHexString(bytes);
    }

    public static bool IsPasswordFieldPresent(IDictionary<string, string> form)
    {
        const string passwordFieldName = "password";
        return form.ContainsKey(passwordFieldName);
    }

    public static string NewAccessToken()
    {
        var rng = new Random();
        var sb = new StringBuilder();
        for (var i = 0; i < 16; i++)
            sb.Append((char)('a' + rng.Next(0, 26)));
        return sb.ToString();
    }
}
