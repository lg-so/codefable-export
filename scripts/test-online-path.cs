using System;
using System.IO;
internal static class OnlinePathTest {
    public static int Main() {
        string root = Path.Combine(Path.GetTempPath(), "CodeFable Test");
        string good = OnlineSetup.SafeDestination(root, "src/main.py");
        if (good != Path.Combine(root, "src", "main.py")) return 1;
        foreach (string bad in new[] {"../escape.txt", "C:/escape.txt", "/escape.txt", "src/../../escape.txt", "file.txt:stream"}) {
            bool rejected=false;
            try { OnlineSetup.SafeDestination(root, bad); } catch (InvalidDataException) { rejected=true; }
            if (!rejected) { Console.WriteLine("Accepted invalid entry: "+bad); return 2; }
        }
        Console.WriteLine("PASS: safe extraction paths"); return 0;
    }
}
