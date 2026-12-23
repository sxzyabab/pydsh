'在应用中打开的应用目录：按平台声明、按顺序尝试的启动器来源'
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=[
    '路径令牌','苹果应用','规格','桌面规格','命令行','文件','应用路径','安装记录',
    'jetbrains产品','在应用中打开目录','启动器','定位器','平台规格','应用条目',
]

@数据类(frozen=True)
class 启动器:
    '一条已声明的启动。种类是 argv 或 shell-open'
    种类:str
    命令:object=None
    参数:tuple=()
    环境:object=None
    隐藏窗口:object=None

    def 转字典(自身)->dict:
        '穷尽失败时按原键组回'
        结果={'kind':自身.种类}
        if 自身.种类=='argv':
            结果['command']=自身.命令
            结果['args']=自身.参数
            if 自身.环境 is not None:
                结果['env']=自身.环境
            if 自身.隐藏窗口 is not None:
                结果['windowsHide']=自身.隐藏窗口
        return 结果

@数据类(frozen=True)
class 定位器:
    '目录里的一种查找。用不到的栏保持空'
    种类:str
    文件系统名:tuple=()
    名称:object=None
    参数:tuple=()
    候选:tuple=()
    可执行名:object=None
    显示名前缀:object=None
    相对启动器:object=None
    带相对启动器:bool=False
    搜索根:object=None
    名前缀:object=None
    桌面标识:object=None
    图标路径:object=None
    启动:object=None
    需要桌面:bool=False

    def 转字典(自身)->dict:
        '穷尽失败时按原键组回'
        结果={'kind':自身.种类}
        if 自身.种类=='app':
            结果['fsNames']=自身.文件系统名
        elif 自身.种类=='cli':
            结果['name']=自身.名称
            结果['args']=自身.参数
            if 自身.需要桌面:
                结果['requiresDesktop']=True
        elif 自身.种类=='file':
            结果['candidates']=自身.候选
            结果['args']=自身.参数
        elif 自身.种类=='app-paths':
            结果['exe']=自身.可执行名
            结果['args']=自身.参数
        elif 自身.种类=='install-record':
            结果['displayNamePrefix']=自身.显示名前缀
            结果['args']=自身.参数
            if 自身.带相对启动器:
                结果['relativeLauncher']=自身.相对启动器
        elif 自身.种类=='scan':
            结果['root']=自身.搜索根
            结果['namePrefix']=自身.名前缀
            结果['relativeLauncher']=自身.相对启动器
            结果['args']=自身.参数
        elif 自身.种类=='fixed':
            结果['launch']=None if 自身.启动 is None else 自身.启动.转字典()
            结果['iconPath']=自身.图标路径
        elif 自身.种类=='desktop':
            结果['desktopId']=自身.桌面标识
            结果['args']=自身.参数
        elif 自身.种类=='github-desktop':
            结果['root']=自身.搜索根
        return 结果

@数据类(frozen=True)
class 平台规格:
    '一个平台上按书写顺序尝试的定位器。桌面标识只在要读 Icon= 时有'
    定位器:tuple
    桌面标识:object=None

@数据类(frozen=True)
class 应用条目:
    '目录里的一条应用。平台表的键是 darwin、win32、linux'
    标识:str
    平台:dict

路径令牌='{path}'#工作区路径占位

def 苹果应用(*文件系统名:object)->平台规格:
    '在 /Applications 和 ~/Applications 里查找这些 bundle'
    return 平台规格((定位器('app',文件系统名=文件系统名),))#只有应用包定位

def 规格(*定位器列:object)->平台规格:
    '由定位器链构成、不带桌面图标标识的平台规格'
    return 平台规格(tuple(定位器列))#按书写顺序尝试

def 桌面规格(桌面标识:object,*定位器列:object)->平台规格:
    '定位器链，加上拥有图标的 Linux desktop 标识'
    return 平台规格(tuple(定位器列),桌面标识)#图标走 Icon=

def 命令行(名称:object,*参数:object)->定位器:
    '进程内解析 PATH 名，再启动解析到的可执行文件'
    return 定位器('cli',名称=名称,参数=参数)#裸名，不是 shell 字符串

def 文件(候选列表:object,*参数:object)->定位器:
    '取第一个存在的展开候选文件'
    return 定位器('file',候选=tuple(候选列表),参数=参数)#模板按书写顺序

def 应用路径(可执行名:object,*参数:object)->定位器:
    '读 Windows App Paths 里这个已注册可执行名'
    return 定位器('app-paths',可执行名=可执行名,参数=参数)#注册表键名

def 安装记录(显示名前缀:object,相对启动器:object=None,*参数:object)->定位器:
    '读 Windows Uninstall 记录，并核验它指向的可执行文件'
    if 相对启动器 is None:#没写就改看 DisplayIcon
        return 定位器('install-record',显示名前缀=显示名前缀,参数=参数)
    return 定位器(
        'install-record',显示名前缀=显示名前缀,参数=参数,
        相对启动器=相对启动器,带相对启动器=True,
    )#InstallLocation 下的相对路径

def jetbrains产品(标识:str,产品名:str,命令行名:str,窗口可执行:str,苹果名列表:tuple)->应用条目:
    'JetBrains：macOS 用 bundle 名，Windows 用版本目录或卸载记录，Linux 用 PATH 或 Toolbox 脚本'
    return 应用条目(标识,{
        'darwin':苹果应用(*苹果名列表),#直接下载和 Toolbox 的拼写
        'win32':规格(
            定位器(
                'scan',搜索根='${ProgramFiles}/JetBrains',名前缀=产品名,
                相对启动器='bin/'+窗口可执行,
            ),
            安装记录(产品名,'bin/'+窗口可执行),
        ),#先扫安装目录，再看卸载记录
        'linux':规格(
            命令行(命令行名),
            文件(('~/.local/share/JetBrains/Toolbox/scripts/'+命令行名,)),
        ),#PATH，然后 Toolbox 脚本
    })

在应用中打开目录=(
    应用条目('finder',{#访达，随系统出货
        'darwin':规格(定位器(
            'fixed',图标路径='/System/Library/CoreServices/Finder.app',
            启动=启动器('shell-open'),
        )),
    }),
    应用条目('explorer',{#资源管理器，随系统出货
        'win32':规格(定位器(
            'fixed',图标路径='${SystemRoot}/explorer.exe',
            启动=启动器('shell-open'),
        )),
    }),
    应用条目('filemanager',{#Linux 默认打开器。只在有桌面会话时提供
        'linux':规格(定位器('cli',名称='xdg-open',需要桌面=True)),
    }),
    应用条目('cursor',{
            'darwin':苹果应用('Cursor.app'),
            'win32':规格(
                应用路径('Cursor.exe'),
                安装记录('Cursor'),
                文件(('${LOCALAPPDATA}/Programs/cursor/Cursor.exe',)),
            ),
            'linux':规格(命令行('cursor')),
    }),
    应用条目('vscode',{
            'darwin':苹果应用('Visual Studio Code.app'),
            'win32':规格(
                应用路径('Code.exe'),
                安装记录('Microsoft Visual Studio Code','Code.exe'),
                文件((
                    '${LOCALAPPDATA}/Programs/Microsoft VS Code/Code.exe',
                    '${ProgramFiles}/Microsoft VS Code/Code.exe',
                )),
            ),
            'linux':桌面规格('code',命令行('code')),
    }),
    应用条目('vscodeinsiders',{
            'darwin':苹果应用('Visual Studio Code - Insiders.app'),
            'win32':规格(
                应用路径('Code - Insiders.exe'),
                安装记录('Microsoft Visual Studio Code Insiders','Code - Insiders.exe'),
                文件(('${LOCALAPPDATA}/Programs/Microsoft VS Code Insiders/Code - Insiders.exe',)),
            ),
            'linux':桌面规格('code-insiders',命令行('code-insiders')),
    }),
    应用条目('windsurf',{
            'darwin':苹果应用('Windsurf.app'),
            'win32':规格(
                应用路径('Windsurf.exe'),
                安装记录('Windsurf'),
                文件(('${LOCALAPPDATA}/Programs/Windsurf/Windsurf.exe',)),
            ),
            'linux':规格(命令行('windsurf')),
    }),
    应用条目('zed',{
            'darwin':苹果应用('Zed.app','Zed Preview.app'),
            'linux':桌面规格(
                'dev.zed.Zed',
                命令行('zed'),
                定位器('desktop',桌面标识='dev.zed.Zed'),
            ),
    }),
    应用条目('sublimetext',{
            'darwin':苹果应用('Sublime Text.app'),
            'win32':规格(
                应用路径('sublime_text.exe'),
                安装记录('Sublime Text'),
                文件(('${ProgramFiles}/Sublime Text/sublime_text.exe',)),
            ),
            'linux':桌面规格('sublime_text',命令行('subl')),
    }),
    应用条目('xcode',{'darwin':规格(定位器('xcode'))}),
    应用条目('androidstudio',{
            'darwin':苹果应用('Android Studio.app'),
            'win32':规格(
                安装记录('Android Studio','bin/studio64.exe'),
                文件(('${ProgramFiles}/Android/Android Studio/bin/studio64.exe',)),
            ),
            'linux':规格(
                命令行('studio'),
                文件((
                    '~/.local/share/JetBrains/Toolbox/scripts/studio',
                    '/opt/android-studio/bin/studio.sh',
                )),
            ),
    }),
    jetbrains产品(
        'intellij','IntelliJ IDEA','idea','idea64.exe',
        ('IntelliJ IDEA.app','IntelliJ IDEA Ultimate.app','IntelliJ IDEA CE.app'),
    ),
    jetbrains产品(
        'pycharm','PyCharm','pycharm','pycharm64.exe',
        ('PyCharm.app','PyCharm Professional.app','PyCharm CE.app','PyCharm Community.app'),
    ),
    jetbrains产品('webstorm','WebStorm','webstorm','webstorm64.exe',('WebStorm.app',)),
    jetbrains产品('phpstorm','PhpStorm','phpstorm','phpstorm64.exe',('PhpStorm.app',)),
    jetbrains产品('goland','GoLand','goland','goland64.exe',('GoLand.app',)),
    jetbrains产品('rider','Rider','rider','rider64.exe',('Rider.app','JetBrains Rider.app')),
    jetbrains产品('rustrover','RustRover','rustrover','rustrover64.exe',('RustRover.app',)),
    应用条目('fork',{
        'darwin':苹果应用('Fork.app'),
        'win32':规格(安装记录('Fork'),文件(('${LOCALAPPDATA}/Fork/Fork.exe',))),
    }),
    应用条目('sourcetree',{'darwin':苹果应用('Sourcetree.app')}),
    应用条目('github',{
        'darwin':苹果应用('GitHub Desktop.app'),
        'win32':规格(定位器('github-desktop',搜索根='${LOCALAPPDATA}/GitHubDesktop')),
    }),
    应用条目('tower',{'darwin':苹果应用('Tower.app')}),
    应用条目('gitkraken',{'darwin':苹果应用('GitKraken.app')}),
    应用条目('smartgit',{'darwin':苹果应用('SmartGit.app')}),
    应用条目('sublimemerge',{
            'darwin':苹果应用('Sublime Merge.app'),
            'win32':规格(
                应用路径('sublime_merge.exe'),
                安装记录('Sublime Merge'),
                文件(('${ProgramFiles}/Sublime Merge/sublime_merge.exe',)),
            ),
            'linux':桌面规格('sublime_merge',命令行('smerge')),
    }),
    应用条目('ghostty',{
            'darwin':苹果应用('Ghostty.app'),
            'linux':桌面规格(
                'com.mitchellh.ghostty',
                命令行('ghostty','--working-directory='+路径令牌),
                定位器('desktop',桌面标识='com.mitchellh.ghostty',参数=('--working-directory='+路径令牌,)),
            ),
    }),
    应用条目('warp',{'darwin':苹果应用('Warp.app')}),
    应用条目('iterm',{'darwin':苹果应用('iTerm.app')}),
    应用条目('kitty',{
            'darwin':苹果应用('kitty.app'),
            'linux':桌面规格(
                'kitty',
                命令行('kitty','--directory'),
                定位器('desktop',桌面标识='kitty',参数=('--directory',)),
            ),
    }),
    应用条目('terminal',{#终端，随 macOS 出货
        'darwin':规格(定位器(
            'fixed',
            图标路径='/System/Applications/Utilities/Terminal.app',
            启动=启动器('argv',命令='open',参数=('-a','Terminal')),
        )),
    }),
    应用条目('windowsterminal',{'win32':规格(命令行('wt','-d'))}),
    应用条目('gitbash',{
            'win32':规格(
                #Git for Windows 登记成 Git version x.y.z。只用 Git 会误中 GitHub Desktop
                安装记录('Git version','git-bash.exe','--cd='+路径令牌),
                文件(('${ProgramFiles}/Git/git-bash.exe',),'--cd='+路径令牌),
            ),
    }),
    应用条目('gnometerminal',{
            'linux':桌面规格(
                'org.gnome.Terminal',
                命令行('gnome-terminal','--working-directory='+路径令牌),
                定位器('desktop',桌面标识='org.gnome.Terminal',参数=('--working-directory='+路径令牌,)),
            ),
    }),
    应用条目('konsole',{
        'linux':桌面规格(
            'org.kde.konsole',
            命令行('konsole','--workdir'),
            定位器('desktop',桌面标识='org.kde.konsole',参数=('--workdir',)),
        ),
    }),
)
