using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;

// These values belong only to child processes. Never change the user's PATH,
// environment, Git configuration, Python installations or application profiles.
internal static class AcademyToolEnvironment {
    internal static void Apply(ProcessStartInfo info, string toolsRoot, string python, string git) {
        string root = Path.GetFullPath(toolsRoot);
        List<string> remove = new List<string>();
        foreach (string key in info.EnvironmentVariables.Keys) {
            if (key.StartsWith("PYTHON",StringComparison.OrdinalIgnoreCase) || key.StartsWith("PIP_",StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("JUPYTER",StringComparison.OrdinalIgnoreCase) || key.StartsWith("IPYTHON",StringComparison.OrdinalIgnoreCase) ||
                key.StartsWith("GIT_",StringComparison.OrdinalIgnoreCase) || key=="VIRTUAL_ENV" || key=="CONDA_PREFIX" || key=="MPLCONFIGDIR") remove.Add(key);
        }
        foreach (string key in remove) info.EnvironmentVariables.Remove(key);
        info.EnvironmentVariables["PYTHONNOUSERSITE"]="1";
        info.EnvironmentVariables["PIP_CONFIG_FILE"]="NUL";
        info.EnvironmentVariables["PIP_DISABLE_PIP_VERSION_CHECK"]="1";
        info.EnvironmentVariables["PIP_NO_INPUT"]="1";
        info.EnvironmentVariables["PIP_CACHE_DIR"]=Path.Combine(root,@"cache\pip");
        info.EnvironmentVariables["MPLCONFIGDIR"]=Path.Combine(root,@"config\matplotlib");
        info.EnvironmentVariables["IPYTHONDIR"]=Path.Combine(root,@"config\ipython");
        info.EnvironmentVariables["JUPYTER_CONFIG_DIR"]=Path.Combine(root,@"config\jupyter");
        info.EnvironmentVariables["JUPYTER_DATA_DIR"]=Path.Combine(root,@"data\jupyter");
        info.EnvironmentVariables["JUPYTER_RUNTIME_DIR"]=Path.Combine(root,@"runtime\jupyter");
        info.EnvironmentVariables["JUPYTER_PREFER_ENV_PATH"]="1";
        info.EnvironmentVariables["GIT_CONFIG_NOSYSTEM"]="1";
        info.EnvironmentVariables["GIT_CONFIG_GLOBAL"]=Path.Combine(root,@"config\gitconfig");
        info.EnvironmentVariables["GIT_TERMINAL_PROMPT"]="0";
        string prefix="";
        if (!String.IsNullOrEmpty(python)) {
            string directory=Path.GetDirectoryName(python);prefix=directory+";";
            string environment=String.Equals(Path.GetFileName(directory),"Scripts",StringComparison.OrdinalIgnoreCase)?Path.GetDirectoryName(directory):directory;
            foreach(string relative in new string[]{@"Library\bin","Scripts","DLLs"}){string candidate=Path.Combine(environment,relative);if(Directory.Exists(candidate))prefix+=candidate+";";}
        }
        if (!String.IsNullOrEmpty(git)) prefix+=Path.GetDirectoryName(git)+";";
        info.EnvironmentVariables["PATH"]=prefix+(info.EnvironmentVariables["PATH"]??"");
    }
}
