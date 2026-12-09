using System.Drawing;

namespace DemoSbom.Api;

internal static class LegacyImageHelper
{
    public static string InspectImage(byte[] data)
    {
        using var stream = new MemoryStream(data);
        using var bitmap = new Bitmap(stream);
        return $"{bitmap.Width}x{bitmap.Height}";
    }
}
