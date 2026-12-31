'把目录条目解析成本机真实持有的启动器，并在看护窗口内分离启动'
from __future__ import annotations
lazy import errno,os,re,signal,subprocess,sys,threading
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器
lazy from ...工具.原生命令 import (
    路径打开工具,
    原生命令工具,
)
lazy from ...工具.原生命令 import (
    桌面条目工具,
)
lazy from ...子进程.子进程 import 父环境工具#去掉凭证形态和 DSH_ 名字
lazy from .异常 import 在应用中打开错误,打开错误工具
lazy from .目录 import 路径令牌,启动器
if 仅类型检查:
    from .目录 import 应用条目,平台规格

__all__=[
    '分离启动应用','解析工具','注册表视图一次',
]

变量模式=re.compile(r'\$\{([^}]+)\}')
百分变量模式=re.compile(r'%([^%]+)%')
注册表值模式=re.compile(r'^\s+(.*?)\s+(REG_SZ|REG_EXPAND_SZ)\s+(.*)$')#reg.exe 的值行
键路径模式=re.compile(r'^HK')#reg query 的子键行以 HK 开头
默认值名模式=re.compile(r'^\(.*\)$')#各语言的默认值名都包在括号里
执行首段引号模式=re.compile(r'^"([^"]+)"')#desktop Exec 的引号路径
执行首段裸名模式=re.compile(r'^\S+')#Exec 没有引号时的第一段
图标后缀模式=re.compile(r',-?\d+$')#DisplayIcon 末尾的图标索引

@数据类(frozen=True)
class 内部事实:
    '一次打开补全后的平台、环境和启动器。调用方没给的字段在这里补上'
    平台:str
    远程拉起:bool
    应用根:object
    环境:object
    家目录:str
    运行:object
    启动:object
    解析可执行:object

@数据类(frozen=True)
class 桌面条目:
    'desktop 主节里的 Exec、TryExec、Icon。没写的栏是 None'
    执行:object=None
    尝试执行:object=None
    图标:object=None

@数据类(frozen=True)
class 图标来源:
    '已解析图标从哪取。种类是 executable 或 app-bundle'
    种类:str
    路径:str

@数据类(frozen=True)
class 已解析启动:
    '本机核验通过的一条启动器。图标和回退可以没有'
    启动器:object
    图标:object=None
    回退启动:object=None

@数据类(frozen=True)
class 卸载记录:
    '一条 Uninstall 记录里用来证明可执行文件的三栏'
    显示名:str
    安装位置:object
    显示图标:object

@数据类(frozen=True)
class 注册表视图:
    '一趟 reg.exe 读到的 App Paths 和卸载记录'
    应用路径:dict
    安装记录:tuple

应用路径根列表=(#用户巢优先，盖住机器巢
    'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\App Paths',
    'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths',
)
卸载根列表=(#用户、64 位机器、32 位机器视图
    'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall',
    'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall',
    'HKLM\\SOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall',
)

def 分离启动应用(命令:object,参数列表:object,选项:dict):
    '分离派生一条界面程序。看护窗口内早退或派生失败就抛出；窗口结束仍在跑则算成功，进程继续留着'
    环境=父环境工具.擦洗父环境()
    if 选项.get('env') is not None:
        环境.update(选项['env'])
    关键字={
        'stdin':subprocess.DEVNULL,
        'stdout':subprocess.DEVNULL,
        'stderr':subprocess.DEVNULL,
        'env':环境,
        'shell':False,#argv，不是命令字符串
    }
    #Windows 分离进程，只有明确要求才藏窗口。POSIX 开新会话
    if os.name=='nt':
        标志=0x00000008#DETACHED_PROCESS
        if 选项.get('windowsHide') is True:
            标志=标志|0x08000000#CREATE_NO_WINDOW
        关键字['creationflags']=标志
    else:
        关键字['start_new_session']=True#父进程退出后子进程还在
    #派生失败在这里抛，相当于 Node 的 error 事件。缺文件由 OSError.errno 认出
    子进程=subprocess.Popen([命令,*list(参数列表)],**关键字)
    结束=threading.Event()
    盒子={}

    def 等退出():
        '在旁路线程里等子进程，主路线程只等看护窗口'
        try:
            盒子['码']=子进程.wait()#信号在 POSIX 上是负数
        except Exception as 错误:
            盒子['错误']=错误
        结束.set()

    等待线程=threading.Thread(target=等退出,daemon=True)#不挡住进程退出
    等待线程.start()
    #窗口结束仍在跑则算已启动，不杀进程
    if not 结束.wait(选项['watchMs']/1000.0):
        return
    if '错误' in 盒子:
        raise 盒子['错误']
    码=盒子['码']
    if 码==0:
        return
    if 码 is not None and 码<0:
        try:
            信号名=signal.Signals(-码).name
        except ValueError:
            信号名=str(-码)
        raise 在应用中打开错误('启动器退出，码为 null，信号 '+信号名)
    raise 在应用中打开错误('启动器退出，码为 '+str(码)+'，信号为 null')

class 解析工具:
    '目录解析、注册表读取与启动执行'
    @staticmethod
    def 去掉两端引号(文本:str)->str:
        '去掉注册表值开头和结尾各一个引号'
        if 文本.startswith('"'):
            文本=文本[1:]
        if 文本.endswith('"'):
            文本=文本[:-1]
        return 文本

    @staticmethod
    def 补全内部事实(内部:dict|None)->内部事实:
        '按运行宿主补全可覆盖事实。没给解析可执行就大声失败'
        if 内部 is None:
            内部={}
        家目录=内部.get('home')#测试可换家目录
        if 家目录 is None:
            家目录=os.path.expanduser('~')
        解析可执行=内部.get('resolveExecutable')
        if 解析可执行 is None:
            raise 在应用中打开错误('open-in-app：需要 internals.resolveExecutable（由子进程能力提供）')
        #平台名对齐 Node。linux 前缀收成 linux，其余沿用 sys.platform
        平台=内部.get('platform')
        if 平台 is None:
            系统名=sys.platform
            if 系统名.startswith('linux'):
                平台='linux'
            else:
                平台=系统名
        ssh值=内部.get('ssh')#SSH 拉起时不探测
        if ssh值 is None:
            ssh值=False
        应用根=内部.get('applicationRoots')#macOS 应用目录根
        if 应用根 is None:
            应用根=('/Applications',os.path.join(家目录,'Applications'))
        环境=内部.get('env')
        if 环境 is None:
            环境=os.environ
        运行=内部.get('run')
        if 运行 is None:
            运行=原生命令工具.运行原生命令
        启动=内部.get('launch')
        if 启动 is None:
            启动=分离启动应用
        return 内部事实(平台,ssh值,应用根,环境,家目录,运行,启动,解析可执行)

    @staticmethod
    def 读取命令输出(命令:str,参数列表:list,超时毫秒:object,事实:内部事实)->str|None:
        '跑一条有期限的宿主命令。成功交回标准输出，派生失败、非零退出和到时都交回 None'
        信号=threading.Event()#到时置位，运行器据此中止
        定时=线程调度器.排期(超时毫秒,信号.set)
        try:
            结果=事实.运行(命令,参数列表,信号)#现有运行器不收第四个 hidden
            return 结果['stdout']#只要退出码 0 的标准输出
        except Exception as 失败:#派生、非零退出、到时都当不可用
            return None
        finally:
            定时()#命令已经结束就拆掉定时器

    @staticmethod
    def 是否目录(路径:str)->bool:
        '路径存在并且是目录'
        try:
            return os.path.isdir(路径)#符号链接指向目录也算
        except OSError as 错误:
            return False

    @staticmethod
    def 是否普通文件(路径:str)->bool:
        '路径存在并且是普通文件'
        try:
            return os.path.isfile(路径)
        except OSError as 错误:
            return False

    @staticmethod
    def 展开候选(模板:object,事实:内部事实)->str|None:
        '展开 ${VAR}，以及开头的 ~/。有变量没设置就没有结果'
        未设=[]

        def 替换(匹配:object)->str:
            '替换一个 ${变量}。没设置就先记下，整段稍后作废'
            变量名=匹配.group(1)
            值=事实.环境.get(变量名)
            if 值 is None:
                未设.append(变量名)
                return 匹配.group(0)#sub 不能交空，先留原文
            return 值

        展开=变量模式.sub(替换,模板)
        if len(未设)>0:
            return None
        if 展开.startswith('~/'):#家目录前缀
            return os.path.join(事实.家目录,展开[2:])
        return 展开

    @staticmethod
    def 展开注册表值(值:str,事实:内部事实)->str|None:
        '展开注册表值里的 %VAR%。有变量没设置就没有结果'
        未设=[]

        def 替换(匹配:object)->str:
            '替换一个 %变量%'
            变量名=匹配.group(1)
            找到=事实.环境.get(变量名)
            if 找到 is None:
                未设.append(变量名)
                return 匹配.group(0)#sub 不能交空，先留原文
            return 找到

        展开=百分变量模式.sub(替换,值)
        if len(未设)>0:
            return None
        return 展开

    @staticmethod
    def 解析注册表转储(转储:str)->dict:
        '把 reg.exe query /s 的输出收成子键到 REG_SZ / REG_EXPAND_SZ 值'
        键表={}#子键路径 → 值名 → 数据
        当前=None
        for 转储行 in re.split(r'\r?\n',转储):
            if 键路径模式.match(转储行):
                当前={}
                键表[转储行.strip()]=当前
                continue
            匹配=注册表值模式.match(转储行)
            if 匹配 is None or 当前 is None:
                continue
            值名=匹配.group(1)#默认值的字样随语言变
            数据=匹配.group(3)
            if 默认值名模式.match(值名):#各种语言都包在括号里，收成同一键
                值名='(Default)'
            当前[值名]=数据.strip()
        return 键表

    @staticmethod
    def 查找桌面条目(桌面标识:object,事实:内部事实)->桌面条目|None:
        '在 XDG applications 目录里按标识读 desktop 条目。都没有则 None'
        for 数据目录 in 解析工具.xdg数据目录(事实):#优先级从高到低
            路径=os.path.join(数据目录,'applications',桌面标识+'.desktop')
            try:
                with open(路径,'r',encoding='utf-8') as 文件:
                    文本=文件.read()
            except OSError as 错误:#没有或读不到，试下一个数据目录
                continue
            字段=桌面条目工具.桌面条目字段(文本)#只认 Desktop Entry 主节
            return 桌面条目(
                字段['Exec'] if 'Exec' in 字段 else None,
                字段['TryExec'] if 'TryExec' in 字段 else None,
                字段['Icon'] if 'Icon' in 字段 else None,
            )#第一个读到的胜出
        return None

    @staticmethod
    def xdg数据目录(事实:内部事实)->list:
        '按优先级排列的 XDG 数据目录'
        return 桌面条目工具.桌面数据目录(事实.家目录,事实.环境)#含 freedesktop 默认

    @staticmethod
    def 平台规格于(应用:应用条目,平台:str)->平台规格|None:
        '条目在 darwin、win32、linux 上的规格。其它平台没有'
        if 平台 not in ('darwin','win32','linux'):
            return None
        return 应用.平台.get(平台)

    @staticmethod
    def 可执行图标(路径:str,事实:内部事实)->图标来源|None:
        '已解析可执行文件的图标来源。只有 Windows 从二进制本身取'
        if 事实.平台=='win32':
            return 图标来源('executable',路径)
        return None

    @staticmethod
    def 自然降序键(名称:str)->tuple:
        '版本名的比较键。数字段按整数，供从新到旧排序'
        键=[]
        for 段 in re.split(r'(\d+)',名称):#数字单独成段，才能按整数比
            if 段.isdigit():
                键.append((0,int(段)))
            else:
                键.append((1,段))
        return tuple(键)

    @staticmethod
    def 是否可执行缺失(错误:object)->bool:
        '这次失败是不是可执行文件已经不在'
        if isinstance(错误,FileNotFoundError):
            return True
        return isinstance(错误,OSError) and 错误.errno==errno.ENOENT

    @staticmethod
    def 执行启动(启动:object,路径:str,看护毫秒:object,事实:内部事实)->str:
        '跑一条启动器，并归成 launched、missing 或 failed'
        种类=启动.种类
        #shell-open 交给操作系统。窗口结束仍在跑则算已启动，晚到的失败丢掉
        if 种类=='shell-open':
            盒子={'结局':'failed'}#窗口内若失败，默认失败
            结束=threading.Event()

            def 跑打开():
                '在旁路等打开动作。窗口已经算成功之后，这里的失败不再改结果'
                try:
                    路径打开工具.打开原生路径(路径,threading.Event(),{#新的未中止信号
                        'platform':事实.平台,
                        'run':事实.运行,
                        'env':事实.环境,
                    })
                    盒子['结局']='launched'
                except Exception as 错误:
                    if 解析工具.是否可执行缺失(错误):
                        盒子['结局']='missing'
                    else:
                        盒子['结局']='failed'
                结束.set()

            打开线程=threading.Thread(target=跑打开,daemon=True)#晚到的结算不挡住请求
            打开线程.start()
            if not 结束.wait(看护毫秒/1000.0):
                return 'launched'
            return 盒子['结局']
        #argv 分离派生。有占位就替换，没有就把目录接在参数后面
        if 种类=='argv':
            参数=启动.参数
            if any(路径令牌 in 段 for 段 in 参数):
                实际参数=[段.replace(路径令牌,路径) for 段 in 参数]
            else:
                实际参数=list(参数)+[路径]
            选项={'watchMs':看护毫秒}
            if 启动.环境 is not None:
                选项['env']=启动.环境
            if 启动.隐藏窗口 is not None:#显式隐藏或显式不隐藏才传
                选项['windowsHide']=启动.隐藏窗口
            try:
                事实.启动(启动.命令,实际参数,选项)
                return 'launched'
            except Exception as 错误:#派生失败或窗口内早退
                if 解析工具.是否可执行缺失(错误):
                    return 'missing'#调用方会重解析这一条
                return 'failed'
        打开错误工具.断言穷尽(启动.转字典())#封闭的启动种类

    @staticmethod
    def 经注册表解析(应用:应用条目,探测超时毫秒:object,注册表:注册表视图一次,事实:内部事实)->已解析启动|None:
        '按本平台定位器的书写顺序，第一个核验通过的启动器胜出'
        平台规格=解析工具.平台规格于(应用,事实.平台)
        if 平台规格 is None:
            return None
        for 定位器 in 平台规格.定位器:
            种类=定位器.种类
            找到=None
            #随系统出货。图标路径不探测，变量没设置才丢掉图标
            if 种类=='fixed':
                图标路径=解析工具.展开候选(定位器.图标路径,事实)
                if 图标路径 is None:
                    图标=None
                elif 事实.平台=='win32':
                    图标=图标来源('executable',图标路径)
                else:
                    图标=图标来源('app-bundle',图标路径)
                找到=已解析启动(定位器.启动,图标)
            #已知应用目录里的 bundle
            elif 种类=='app':
                for 根 in 事实.应用根:
                    if 找到 is not None:
                        break
                    for 文件名 in 定位器.文件系统名:
                        包=os.path.join(根,文件名)
                        if 解析工具.是否目录(包):
                            找到=已解析启动(
                                启动器('argv',命令='open',参数=('-a',包)),
                                图标来源('app-bundle',包),
                            )
                            break
            #跟随 xcode-select -p，Developer 的上两级才是 .app
            elif 种类=='xcode':
                开发者目录=解析工具.读取命令输出('xcode-select',['-p'],探测超时毫秒,事实)
                if 开发者目录 is not None:
                    包=os.path.dirname(os.path.dirname(开发者目录.strip()))
                    if 包.endswith('.app') and 解析工具.是否目录(包):
                        找到=已解析启动(
                            启动器('argv',命令='xed'),
                            图标来源('app-bundle',包),
                            启动器('argv',命令='open',参数=('-a',包)),
                        )
            #PATH 上的名字。没有桌面会话时不提供
            elif 种类=='cli':
                需要桌面=定位器.需要桌面 is True
                桌面可用=True
                if 需要桌面:
                    桌面可用=路径打开工具.可打开原生路径({'platform':事实.平台,'env':dict(事实.环境)})
                if 桌面可用:
                    命中=事实.解析可执行(定位器.名称)
                    if 命中 is not None:
                        找到=已解析启动(
                            启动器('argv',命令=命中,参数=定位器.参数),
                            解析工具.可执行图标(命中,事实),
                        )
            #第一个存在的候选文件
            elif 种类=='file':
                for 候选模板 in 定位器.候选:
                    路径=解析工具.展开候选(候选模板,事实)
                    if 路径 is not None and 解析工具.是否普通文件(路径):
                        找到=已解析启动(
                            启动器('argv',命令=路径,参数=定位器.参数),
                            解析工具.可执行图标(路径,事实),
                        )
                        break
            #版本目录，数字感知后新的优先
            elif 种类=='scan':
                根=解析工具.展开候选(定位器.搜索根,事实)
                if 根 is not None:
                    try:
                        条目列表=os.listdir(根)
                    except OSError as 错误:#根不存在或读不到
                        条目列表=None
                    if 条目列表 is not None:
                        版本列表=sorted(
                            [条目项 for 条目项 in 条目列表 if 条目项.startswith(定位器.名前缀)],
                            key=解析工具.自然降序键,
                            reverse=True,
                        )
                        for 版本 in 版本列表:
                            启动器路径=os.path.join(根,版本,定位器.相对启动器)
                            if 解析工具.是否普通文件(启动器路径):
                                找到=已解析启动(
                                    启动器('argv',命令=启动器路径,参数=定位器.参数),
                                    解析工具.可执行图标(启动器路径,事实),
                                )
                                break
            #App Paths 的默认值
            elif 种类=='app-paths':
                目标=注册表.读取().应用路径.get(定位器.可执行名.lower())
                if 目标 is not None and 解析工具.是否普通文件(目标):
                    找到=已解析启动(
                        启动器('argv',命令=目标,参数=定位器.参数),
                        图标来源('executable',目标),
                    )
            #Uninstall 记录证明的可执行文件
            elif 种类=='install-record':
                相对=定位器.相对启动器 if 定位器.带相对启动器 else None
                for 记录 in 注册表.读取().安装记录:
                    if not 记录.显示名.startswith(定位器.显示名前缀):
                        continue
                    启动器路径=None
                    安装位置=记录.安装位置
                    if 相对 is not None and 安装位置 not in (None,''):
                        展开位置=解析工具.展开注册表值(解析工具.去掉两端引号(安装位置),事实)
                        if 展开位置 is not None:
                            候选=os.path.join(展开位置,相对)
                            if 解析工具.是否普通文件(候选):
                                启动器路径=候选
                    if 启动器路径 is None and 记录.显示图标 is not None:
                        裸=图标后缀模式.sub('',记录.显示图标)#去掉 ,0 这类索引
                        裸=解析工具.去掉两端引号(裸).strip()
                        展开图标=解析工具.展开注册表值(裸,事实)
                        if 展开图标 is not None and 展开图标.lower().endswith('.exe') and 解析工具.是否普通文件(展开图标):
                            启动器路径=展开图标
                    if 启动器路径 is not None:
                        找到=已解析启动(
                            启动器('argv',命令=启动器路径,参数=定位器.参数),
                            图标来源('executable',启动器路径),
                        )
                        break
            #版本目录里的 exe 和 cli.js 要同时在
            elif 种类=='github-desktop':
                根=解析工具.展开候选(定位器.搜索根,事实)
                if 根 is not None:
                    try:
                        版本列表=sorted(
                            [条目名 for 条目名 in os.listdir(根) if 条目名.startswith('app-')],
                            key=解析工具.自然降序键,
                            reverse=True,
                        )
                    except OSError as 错误:#安装根不存在或读不到
                        版本列表=None
                    if 版本列表 is not None:
                        for 版本 in 版本列表:
                            目录路径=os.path.join(根,版本)
                            可执行=os.path.join(目录路径,'GitHubDesktop.exe')
                            命令行文件=os.path.join(目录路径,'resources','app','cli.js')
                            if 解析工具.是否普通文件(可执行) and 解析工具.是否普通文件(命令行文件):
                                找到=已解析启动(
                                    启动器(
                                        'argv',命令=可执行,参数=(命令行文件,'open'),
                                        环境={'ELECTRON_RUN_AS_NODE':'1'},隐藏窗口=True,
                                    ),
                                    图标来源('executable',可执行),
                                )
                                break
            #TryExec 优先，空串也算写了；否则取 Exec 第一段
            elif 种类=='desktop':
                条目=解析工具.查找桌面条目(定位器.桌面标识,事实)
                if 条目 is not None:
                    候选=条目.尝试执行#有 TryExec 就用它，包括空串
                    if 候选 is None:
                        执行=条目.执行
                        if 执行 is None:
                            候选=None
                        else:
                            引号匹配=执行首段引号模式.match(执行)
                            if 引号匹配 is not None:
                                候选=引号匹配.group(1)
                            else:
                                裸匹配=执行首段裸名模式.match(执行)
                                候选=None if 裸匹配 is None else 裸匹配.group(0)
                    if 候选 is not None and 候选!='':
                        if os.path.isabs(候选):
                            命中路径=候选 if 解析工具.是否普通文件(候选) else None
                        else:
                            命中路径=事实.解析可执行(候选)#裸名走 PATH
                        if 命中路径 is not None:
                            找到=已解析启动(启动器('argv',命令=命中路径,参数=定位器.参数))
            else:
                打开错误工具.断言穷尽(定位器.转字典())#封闭的定位种类
            if 找到 is not None:
                return 找到
        return None

    @staticmethod
    def 启动已解析(已解析:已解析启动,路径:str,看护毫秒:object,内部:dict|None=None)->str:
        '先跑主启动器。主启动器没打开且声明了回退，再跑回退。试过的可执行文件不见了就返回 missing'
        if 内部 is None:
            内部={}
        完成=解析工具.补全内部事实(内部)
        主结局=解析工具.执行启动(已解析.启动器,路径,看护毫秒,完成)
        回退=已解析.回退启动
        if 主结局=='launched' or 回退 is None:
            return 主结局
        回退结局=解析工具.执行启动(回退,路径,看护毫秒,完成)
        if 回退结局=='launched':
            return 'launched'
        if 主结局=='missing' or 回退结局=='missing':#任一文件不见了都要重解析
            return 'missing'
        return 'failed'

class 注册表视图一次:
    '一趟检测最多读一次注册表'
    def __init__(自身,超时毫秒:object,事实:内部事实):
        '记下这一趟的期限和已补全事实'
        自身.超时毫秒=超时毫秒#每条 reg.exe 的期限
        自身.事实=事实
        自身.视图=None

    def 读取(自身)->注册表视图:
        '第一次调用时读 App Paths 和 Uninstall。根失败或缺失就跳过'
        if 自身.视图 is None:
            #小写 exe 名 → 默认值路径。先写入的用户巢保留
            应用路径表={}
            安装记录列表=[]#DisplayName，以及可选的位置和图标
            for 根 in 应用路径根列表:
                转储=解析工具.读取命令输出('reg.exe',['query',根,'/s'],自身.超时毫秒,自身.事实)
                if 转储 is None:#这条根没有或查询失败
                    continue
                for 键,值表 in 解析工具.解析注册表转储(转储).items():
                    可执行名=键[键.rfind('\\')+1:].lower()#最后一段。测试在 POSIX 上也不用 basename
                    目标=值表.get('(Default)')
                    if (not 可执行名.endswith('.exe')) or 目标 is None or 可执行名 in 应用路径表:
                        continue
                    展开=解析工具.展开注册表值(解析工具.去掉两端引号(目标),自身.事实)
                    if 展开 is not None:
                        应用路径表[可执行名]=展开
            #没有 DisplayName 的键不是一条安装记录
            for 根 in 卸载根列表:
                转储=解析工具.读取命令输出('reg.exe',['query',根,'/s'],自身.超时毫秒,自身.事实)
                if 转储 is None:
                    continue
                for 值表 in 解析工具.解析注册表转储(转储).values():
                    显示名=值表.get('DisplayName')
                    if 显示名 is None:
                        continue
                    安装记录列表.append(卸载记录(
                        显示名,
                        值表.get('InstallLocation'),
                        值表.get('DisplayIcon'),
                    ))
            自身.视图=注册表视图(应用路径表,tuple(安装记录列表))
        return 自身.视图
