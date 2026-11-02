using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

internal static class InstallLocation {
    internal static string OnC = @"C:\MBANI Academy";
    internal static string Normalize(string value) {
        if(String.IsNullOrWhiteSpace(value))throw new ArgumentException("Choose an installation folder.");
        string path=value.Trim();
        if(Regex.IsMatch(path,@"^[A-Za-z]:[\\/]*$"))path=path.Substring(0,2)+@"\MBANI Academy";
        if(!Path.IsPathRooted(path))throw new ArgumentException("Enter a full path, such as C:\\MBANI Academy.");
        path=Path.GetFullPath(path).TrimEnd(Path.DirectorySeparatorChar);
        string windows=Environment.GetFolderPath(Environment.SpecialFolder.Windows).TrimEnd('\\');
        string home=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile).TrimEnd('\\');
        if(String.Equals(path,home,StringComparison.OrdinalIgnoreCase)||String.Equals(path,windows,StringComparison.OrdinalIgnoreCase)||path.StartsWith(windows+"\\",StringComparison.OrdinalIgnoreCase)||
            String.Equals(path,Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),StringComparison.OrdinalIgnoreCase)||String.Equals(path,Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Choose a dedicated Academy folder, such as C:\\MBANI Academy.");
        if(File.Exists(path))throw new ArgumentException("That path is a file. Choose an Academy folder.");
        return path;
    }
    internal static void CheckWritable(string path) {
        path=Normalize(path);bool created=!Directory.Exists(path);string probe=Path.Combine(path,".mbani-write-test-"+Guid.NewGuid().ToString("N"));
        try {Directory.CreateDirectory(path);using(FileStream output=new FileStream(probe,FileMode.CreateNew,FileAccess.Write,FileShare.None)){output.WriteByte(1);}File.Delete(probe);}
        catch(Exception error) {if(!(error is IOException)&&!(error is UnauthorizedAccessException))throw;throw new IOException("Windows did not allow installation in "+path+". Choose a C: drive folder your Windows user can write to, or ask the folder owner for access. No existing tool settings were changed.",error);}
        finally {try{if(File.Exists(probe))File.Delete(probe);}catch{}try{if(created&&Directory.Exists(path)&&Directory.GetFileSystemEntries(path).Length==0)Directory.Delete(path,false);}catch{}}
    }
    internal static int SelfTest(string report) {
        List<string> checks=new List<string>();Action<bool,string> need=delegate(bool ok,string name){if(!ok)throw new Exception(name);checks.Add(name);};
        need(Normalize(@"C:\")==OnC,"C drive root becomes a dedicated Academy folder");
        need(Normalize("C://")==OnC,"C forward-slash drive notation is supported");
        need(Normalize("C:")==OnC,"Bare C drive notation is supported");
        need(Normalize(@"C:\Apps\Academy")==@"C:\Apps\Academy","Custom C drive subfolder is retained");
        bool denied=false;try{Normalize(Environment.GetFolderPath(Environment.SpecialFolder.Windows));}catch(ArgumentException){denied=true;}need(denied,"Windows system folder is rejected");
        denied=false;try{Normalize("relative-folder");}catch(ArgumentException){denied=true;}need(denied,"Relative installation path is rejected");
        string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"MBANI-App-Tests","location-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
        string folder=Path.Combine(root,"Academy");CheckWritable(folder);need(!Directory.Exists(folder),"Write preflight removes only its new empty test folder");
        Directory.CreateDirectory(folder);string keep=Path.Combine(folder,"keep.txt");File.WriteAllText(keep,"preserve");CheckWritable(folder);need(File.ReadAllText(keep)=="preserve","Write preflight preserves existing folder contents");
        denied=false;try{Normalize(keep);}catch(ArgumentException){denied=true;}need(denied,"File target is rejected");
        File.WriteAllText(report,new JavaScriptSerializer().Serialize(new{passed=true,checks=checks}),new System.Text.UTF8Encoding(false));return 0;
    }
}
