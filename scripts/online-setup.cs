using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

internal static class OnlineSetup {
    internal static string SafeDestination(string root, string name) {
        if (String.IsNullOrEmpty(name) || name.IndexOf(':') >= 0 || Path.IsPathRooted(name))
            throw new InvalidDataException("Invalid archive path");
        foreach (string segment in name.Split('/', '\\')) {
            if (segment == "..") throw new InvalidDataException("Traversal in archive path");
        }
        string basePath=Path.GetFullPath(root).TrimEnd(Path.DirectorySeparatorChar)+Path.DirectorySeparatorChar;
        string target=Path.GetFullPath(Path.Combine(basePath,name.Replace('/',Path.DirectorySeparatorChar)));
        if (!target.StartsWith(basePath,StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Archive path escaped root");
        return target;
    }
    static void CheckDirectory(string root, string path) {
        for(string current=path; current!=null && current.Length>=root.Length; current=Path.GetDirectoryName(current)) {
            if (Directory.Exists(current) && (File.GetAttributes(current) & FileAttributes.ReparsePoint)!=0)
                throw new IOException("Pasta com redirecionamento nao permitida: "+current);
            if(String.Equals(current,root,StringComparison.OrdinalIgnoreCase)) break;
        }
    }
    static void Extract(string root) {
        using(Stream payload=Assembly.GetExecutingAssembly().GetManifestResourceStream("CodeFablePayload"))
        using(ZipArchive archive=new ZipArchive(payload,ZipArchiveMode.Read)) {
            foreach(ZipArchiveEntry entry in archive.Entries) {
                if(entry.FullName=="./" || entry.FullName==".") continue;
                string target=SafeDestination(root,entry.FullName);
                if(String.IsNullOrEmpty(entry.Name)) {
                    CheckDirectory(root,target); Directory.CreateDirectory(target); continue;
                }
                CheckDirectory(root,Path.GetDirectoryName(target));
                if(File.Exists(target) && (File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)
                    throw new IOException("Arquivo com redirecionamento nao permitido");
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                using(Stream src=entry.Open())
                using(FileStream dst=File.Create(target)) src.CopyTo(dst);
            }
        }
    }
    static void RunScript(string root,string script) {
        string ps=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"WindowsPowerShell","v1.0","powershell.exe");
        var info=new ProcessStartInfo(ps,"-NoProfile -NonInteractive -ExecutionPolicy Bypass -File \""+Path.Combine(root,"scripts",script)+"\"");
        info.WorkingDirectory=root; info.UseShellExecute=false;
        using(Process p=Process.Start(info)) { p.WaitForExit(); if(p.ExitCode!=0) throw new IOException("Falha na configuracao (codigo "+p.ExitCode+")."); }
    }
    [STAThread]
    public static int Main(string[] args) {
        bool test=args.Length==2 && args[0]=="--test-dir";
        if(args.Length!=0 && !test) { Console.Error.WriteLine("Invalid arguments."); return 2; }
        string root=test?Path.GetFullPath(args[1]):Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","CodeFable Export Online");
        if(!test && MessageBox.Show("Instalar o CodeFable Export neste computador?\n\nOs componentes oficiais serao baixados automaticamente. E necessario estar conectado a internet.","CodeFable Export",MessageBoxButtons.OKCancel,MessageBoxIcon.Information)!=DialogResult.OK) return 0;
        try {
            if(Directory.Exists(root)) {
                CheckDirectory(root,root);
                if(Directory.GetFileSystemEntries(root).Length!=0 && !File.Exists(Path.Combine(root,"online-distribution.txt")))
                    throw new IOException("A pasta de destino ja existe e nao pertence ao CodeFable Export.");
            } else Directory.CreateDirectory(root);
            Console.WriteLine("CodeFable Export - configuracao online");
            Console.WriteLine("Destino: "+root);
            Extract(root);
            RunScript(root,"install-online.ps1");
            if(!File.Exists(Path.Combine(root,".tools","online-ready.txt"))) throw new IOException("Configuracao incompleta.");
            if(!test) {
                RunScript(root,"register-online.ps1");
                MessageBox.Show("CodeFable Export instalado. Abra pelo menu Iniciar.","CodeFable Export",MessageBoxButtons.OK,MessageBoxIcon.Information);
            }
            Console.WriteLine("PASS: CodeFable Export ready.");
            return 0;
        } catch(Exception ex) {
            Console.Error.WriteLine(ex.Message);
            if(!test) MessageBox.Show("Nao foi possivel concluir a instalacao.\n"+ex.Message+"\nVerifique a conexao e tente novamente.","CodeFable Export",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
