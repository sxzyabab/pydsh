import json,os,platform,re,shutil,stat,sys,tempfile,threading
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.schemastery import 字符串字段
from ...内核.工具 import 定义工具
from .异常 import 工作区依赖错误

__all__=['工具_工作区依赖插件','配置','语法解析主运行时','读取主运行时','工作区依赖路径','解析主运行时','安装主运行时']

配置={
    'source':字符串字段(最小长度=1,可空=False),
    'root':字符串字段(最小长度=1),
}

版本形态=re.compile(r'^\d+\.\d+\.\d+(?:[-+][\w.-]+)?$',re.ASCII)
平台表=('win32','darwin','linux')
发行名形态=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$',re.ASCII)
发行版本形态=re.compile(r'^\d[\w.!+-]*$',re.ASCII)
摘要形态=re.compile(r'^[a-f0-9]{64}$',re.ASCII)

def 是否版本(版本串):
    '发行版本串'
    return isinstance(版本串,str) and 版本形态.search(版本串) is not None

def 是否发行表(发行表):
    '发行名到版本'
    if not isinstance(发行表,dict):
        return False
    for 发行名,发行版本 in 发行表.items():
        if 发行名形态.search(发行名) is None or not isinstance(发行版本,str) or 发行版本形态.search(发行版本) is None:
            return False
    return True

def 当前架构():
    'x64 或 arm64'
    机=platform.machine().lower()
    if 机 in ('x86_64','amd64'):
        return 'x64'
    if 机 in ('arm64','aarch64'):
        return 'arm64'
    return 机

def 语法解析主运行时(运行时记录):
    '校验 runtime.json 并规范化遗留 components'
    #遗留文件把版本放在 components，新文件放在顶层
    if not isinstance(运行时记录,dict):
        raise 工作区依赖错误('主运行时: 元数据无效')
    遗留='components' in 运行时记录
    版本面=运行时记录['components'] if 遗留 else 运行时记录
    if not isinstance(版本面,dict) or (遗留 and any(组件名 in 运行时记录 for 组件名 in ('python','node','pnpm'))):
        raise 工作区依赖错误('主运行时: 元数据无效')

    #平台、架构、版本和摘要有一项对不上就拒绝
    桌面版本=运行时记录.get('desktopVersion')
    平台名=运行时记录.get('platform')
    架构=运行时记录.get('arch')
    载荷摘要=运行时记录.get('payloadDigest') if 'payloadDigest' in 运行时记录 else None
    python=版本面.get('python')
    node=版本面.get('node') if 'node' in 版本面 else None
    pnpm=版本面.get('pnpm') if 'pnpm' in 版本面 else None
    python包=运行时记录.get('pythonPackages') if 'pythonPackages' in 运行时记录 else ({} if 遗留 else None)
    if (not isinstance(桌面版本,str) or 桌面版本==''
            or not isinstance(平台名,str) or 平台名 not in 平台表
            or not isinstance(架构,str) or 架构 not in ('x64','arm64')
            or not 是否版本(python)
            or (node is not None and not 是否版本(node))
            or (pnpm is not None and (not 是否版本(pnpm) or node is None))
            or (载荷摘要 is not None and (not isinstance(载荷摘要,str) or 摘要形态.search(载荷摘要) is None))
            or not 是否发行表(python包)):
        raise 工作区依赖错误('主运行时: 元数据无效')

    #发行名按连字符折叠后不得撞名；遗留 numpy 与 pandas 还要和顶层一致
    条目=list(python包.items())
    发行={}
    for 发行名,发行版本 in 条目:
        规范=re.sub(r'[-_.]+','-',发行名.lower(),count=0)
        if 规范 in 发行:
            raise 工作区依赖错误('主运行时: 元数据无效')
        发行[规范]=发行版本
    if len(发行)!=len(条目):
        raise 工作区依赖错误('主运行时: 元数据无效')
    if 遗留:
        for 包名 in ('numpy','pandas'):
            if not 是否版本(版本面.get(包名)):
                raise 工作区依赖错误('主运行时: 元数据无效')
            版本=发行.get(包名)
            if 版本 is not None and 版本!=版本面[包名]:
                raise 工作区依赖错误('主运行时: '+包名+' 发行版本冲突')

    #只把认过的字段收成规范化结果
    结果={
        'desktopVersion':桌面版本,
        'platform':平台名,
        'arch':架构,
        'python':python,
        'pythonPackages':python包,
    }
    if 载荷摘要 is not None:
        结果['payloadDigest']=载荷摘要
    if node is not None:
        结果['node']=node
    if pnpm is not None:
        结果['pnpm']=pnpm
    return 结果

def 读取主运行时(根):
    '读并规范化构建元数据，不改源文件'
    文件=open(os.path.join(根,'runtime.json'),'r',encoding='utf-8')
    try:
        文本=文件.read()
    finally:
        文件.close()
    return 语法解析主运行时(json.loads(文本))

def 工作区依赖路径(根,清单):
    '按平台解析解释器与库位置'
    依赖=os.path.join(根,'dependencies')
    视窗=清单['platform']=='win32'
    结果={
        'python':os.path.join(依赖,'python','python.exe') if 视窗 else os.path.join(依赖,'python','bin','python3'),
        'pythonPackages':os.path.join(依赖,'python','Lib','site-packages') if 视窗 else os.path.join(
            依赖,'python','lib','python'+'.'.join(清单['python'].split('.')[0:2]),'site-packages',
        ),
        'pythonDistributions':清单['pythonPackages'],
    }
    if 'node' in 清单:
        结果['node']=os.path.join(依赖,'node','bin','node.exe' if 视窗 else 'node')
        结果['nodePackages']=os.path.join(依赖,'node','node_modules')
    if 'pnpm' in 清单:
        结果['pnpm']=os.path.join(依赖,'pnpm','bin','pnpm.mjs')
    return 结果

def 校验载荷条目(路径表):
    '确认文件与目录存在且类型正确'
    项表=[
        (路径表.get('python'),'file'),
        (路径表.get('node'),'file'),
        (路径表.get('pnpm'),'file'),
        (路径表.get('pythonPackages'),'directory'),
        (路径表.get('nodePackages'),'directory'),
    ]
    for 路径,种类 in 项表:
        if 路径 is None:
            continue
        信息=os.stat(路径)
        是文件=stat.S_ISREG(信息.st_mode)
        是目录=stat.S_ISDIR(信息.st_mode)
        if 种类=='file' and not 是文件:
            raise 工作区依赖错误('主运行时: 期望文件条目')
        if 种类=='directory' and not 是目录:
            raise 工作区依赖错误('主运行时: 期望目录条目')

def 存在路径(路径):
    '路径存在且不是符号链接'
    try:
        信息=os.lstat(路径)
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(信息.st_mode):
        raise 工作区依赖错误('主运行时: 安装路径是文件系统链接')
    return True

def 兼容清单(来源):
    '读清单并核对本机'
    清单=读取主运行时(来源)
    本平台='win32' if sys.platform=='win32' else sys.platform
    if 清单['platform']!=本平台 or 清单['arch']!=当前架构():
        raise 工作区依赖错误('主运行时: 平台或架构不兼容')
    return 清单

def 解析主运行时(来源):
    '就地使用载荷，不拷贝'
    路径表=工作区依赖路径(来源,兼容清单(来源))
    校验载荷条目(路径表)
    return 路径表

def 安装主运行时(来源,根):
    '拷贝到本地安装目录；失败时保留完整旧树'
    #先把 .previous 换回，再看现树是不是已经同一份清单
    清单=兼容清单(来源)
    os.makedirs(os.path.dirname(根),exist_ok=True)
    先前=根+'.previous'
    先前在=存在路径(先前)
    根在=存在路径(根)
    if not 根在 and 先前在:
        os.rename(先前,根)
    if 存在路径(os.path.join(根,'runtime.json')) and 紧凑json编码(读取主运行时(根))==紧凑json编码(清单):
        路径表=工作区依赖路径(根,清单)
        校验载荷条目(路径表)
        return 路径表

    #拷进暂存并校验；替换失败时把旧树从 .previous 换回
    暂存=tempfile.mkdtemp(prefix='.primary-runtime-',dir=os.path.dirname(根))
    try:
        shutil.copytree(来源,暂存,dirs_exist_ok=True,symlinks=False)
        路径表=工作区依赖路径(暂存,清单)
        校验载荷条目(路径表)
        shutil.rmtree(先前,ignore_errors=True)
        替换中=存在路径(根)
        if 替换中:
            os.rename(根,先前)
        try:
            os.rename(暂存,根)
        except OSError:
            if 替换中:
                os.rename(先前,根)
            raise
        shutil.rmtree(先前,ignore_errors=True)
    finally:
        shutil.rmtree(暂存,ignore_errors=True)
    return 工作区依赖路径(根,清单)

class 工具_工作区依赖插件:
    '登记只读路径查询；首次调用准备载荷'
    依赖=['tools']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        'source 与 root 必须是绝对路径；首次调用才准备载荷'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        来源=配置值['source']
        根=配置值['root'] if 'root' in 配置值 else None
        if not os.path.isabs(来源) or (根 is not None and not os.path.isabs(根)):
            raise 工作区依赖错误('工作区依赖: source 与 root 必须是绝对路径')

        #准备放在锁里，拆除时只等这一次做完
        准备={'值':None}
        锁=threading.Lock()
        def 拆除效果():
            '等正在进行的准备结束'
            def 清理():
                '准备在锁里做完，这里只等锁放开'
                with 锁:
                    return None
            return 清理
        上下文.副作用(拆除效果)

        #登记只读查询；渲染与执行闭包共用上面的准备锁
        def 渲染(参数,结果值):
            '缩进 JSON'
            return [{'type':'text','text':json.dumps(结果值,ensure_ascii=False,indent=2,allow_nan=False)}]
        def 执行(参数,执行上下文):
            '首次调用准备载荷，后来的调用复用同一结果'
            with 锁:
                if 准备['值'] is None:
                    try:
                        if 根 is None:
                            准备['值']=解析主运行时(来源)
                        else:
                            准备['值']=安装主运行时(来源,根)
                    except BaseException:
                        准备['值']=None
                        raise
                return 准备['值']
        def 呈现调用(参数):
            '通用读卡片'
            return {'card':'generic','title':'加载工作区依赖','kind':'read'}
        上下文.tools.登记(定义工具({
            'name':'load_workspace_dependencies',
            'description':'取得捆绑的 Python 和库目录的绝对路径，以及捆绑的 Python 发行版版本。载荷提供时还包括 Node.js 和 pnpm 路径。Python 包含 numpy、pandas、python-docx、python-pptx、openpyxl、Pillow、lxml 和 XlsxWriter。除非用户或工作区指令选择了别的环境，处理 Office 文件时使用这些库。当返回了 Node.js 和 pnpm 路径时，用那个 Node 可执行文件和 pnpm 脚本路径来运行 pnpm。这不会改变 PATH 或包管理器设置。',
            'parameters':{},
            'output':{
                'schema':{
                    'type':'object','additionalProperties':False,
                    'properties':{
                        'python':{'type':'string','required':True},
                        'node':{'type':'string','description':'载荷未附带 Node.js 时不出现。'},
                        'pnpm':{'type':'string','description':'载荷未附带 pnpm 时不出现。'},
                        'pythonPackages':{'type':'string','required':True},
                        'nodePackages':{'type':'string','description':'载荷未附带 Node.js 时不出现。'},
                        'pythonDistributions':{'type':'object','additionalProperties':True,'required':True,'description':'runtime.json 里记录的捆绑发行版名称和版本；不包括用户后来安装的内容。'},
                    },
                },
                'render':渲染,
            },
            'execute':执行,
            'presentCall':呈现调用,
        }))

default=工具_工作区依赖插件
