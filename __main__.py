'命令行入口。web 交给网页插件，配置档交给加载器'
import json,os,sys
from dataclasses import dataclass as 数据类

版本='0.1.0.dev2'

帮助示例='''
示例:
  pydsh web
  pydsh tui
'''


@数据类
class 启动调用:
    '一次命令行解析的结果。字段与旗标的对应见 解析dsh命令行参数'
    模式:str
    配置档名:str|None=None
    补丁:list|None=None
    转储配置:bool=False
    转储默认配置:bool=False
    仅默认层:bool=False
    应用参数:list|None=None


def 报错(消息,错误码=1):
    '写一行标准错误后退出'
    sys.stderr.write(消息 if 消息.endswith('\n') else 消息+'\n')
    raise SystemExit(错误码)


def 吃带值(标志,内联值,下标,令牌,缺值文案):
    '取一个旗标的值。内联等号优先，否则取下一项'
    if 内联值 is not None:
        return 内联值,下标+1
    下标+=1
    if 下标>=len(令牌):
        报错(缺值文案)
    return 令牌[下标],下标+1


def 有父级选项(调用):
    '是否带上了只在启动器层生效的旗标'
    return (调用.配置档名 is not None
        or 调用.补丁 is not None
        or 调用.转储配置
        or 调用.转储默认配置)


def 拒绝父级选项(子命令,调用):
    '子命令不接受启动器层的旗标'
    if 有父级选项(调用):
        报错('错误：'+子命令+' 不接受上级的 --profile、--patch、--dump-config 或 --dump-default-config')


def 解析启动调用(配置档名,补丁,*,转储配置,转储默认配置,应用参数):
    '校验组合后的旗标并给出启动调用。两种转储都不能带应用参数'
    if '' in 补丁:
        报错('错误：--patch 需要一个路径')
    if 转储配置 and 转储默认配置:
        报错('错误：--dump-config 和 --dump-default-config 不能同时使用')
    if not (转储配置 or 转储默认配置):
        return 启动调用('profile',配置档名,补丁,应用参数=应用参数)
    if len(应用参数)>0:
        报错('错误：转储配置不能带应用参数，收到了：'
            +' '.join(json.dumps(项,ensure_ascii=False) for 项 in 应用参数))
    if 转储默认配置 and len(补丁)>0:
        报错('错误：--dump-default-config 只打印组合包层，不能带 --patch')
    return 启动调用('dump-config',配置档名,补丁,转储配置=转储配置,
        转储默认配置=转储默认配置,仅默认层=转储默认配置)


def 解析plugin(剩余,上级调用):
    '解析 plugin 子命令的 --profile 与转发参数'
    拒绝父级选项('plugin',上级调用)
    配置档名=None
    转发参数=[]
    下标=0
    while 下标<len(剩余):
        令牌=剩余[下标]
        if 令牌=='--profile' or 令牌.startswith('--profile='):
            内联=令牌.split('=',1)[1] if 令牌.startswith('--profile=') else None
            配置档名,下标=吃带值('--profile',内联,下标,剩余,'错误：--profile 需要一个名字')
            continue
        转发参数.append(令牌)
        下标+=1
    if 配置档名 is None:
        报错('错误：--profile <名称> 是必填的')
    if 配置档名=='':
        报错('错误：--profile 需要一个名字')
    if len(转发参数)==0:
        报错('错误：plugin 需要转发参数（例如 add <包名>）')
    return 启动调用('plugin',配置档名,应用参数=转发参数)


def 解析dsh命令行参数(参数列表):
    '解析启动器旗标，遇到第一个非旗标就停下，其余交给应用'
    令牌=list(参数列表)
    配置档名=None
    补丁=None
    转储配置=False
    转储默认配置=False
    下标=0
    while 下标<len(令牌):
        当前=令牌[下标]
        if 当前 in ('-V','--version'):
            print(版本)
            raise SystemExit(0)
        if 当前=='--':
            剩余=令牌[下标+1:]
            break
        if 当前=='--profile' or 当前.startswith('--profile='):
            内联=当前.split('=',1)[1] if 当前.startswith('--profile=') else None
            配置档名,下标=吃带值('--profile',内联,下标,令牌,'错误：--profile 需要一个名字')
            continue
        if 当前=='--patch' or 当前.startswith('--patch='):
            内联=当前.split('=',1)[1] if 当前.startswith('--patch=') else None
            路径,下标=吃带值('--patch',内联,下标,令牌,'错误：--patch 需要一个路径')
            if 补丁 is None:
                补丁=[]
            补丁.append(路径)
            continue
        if 当前=='--dump-config':
            转储配置=True
            下标+=1
            continue
        if 当前=='--dump-default-config':
            转储默认配置=True
            下标+=1
            continue
        if 当前=='plugin':
            return 解析plugin(令牌[下标+1:],启动调用('profile',配置档名,补丁,
                转储配置=转储配置,转储默认配置=转储默认配置))
        剩余=令牌[下标:]
        break
    else:
        剩余=[]
    if 配置档名 is None:
        if any(项 in ('-h','--help') for 项 in 剩余):
            打印启动器帮助()
        报错('错误：--profile <名称> 是必填的')
    if 配置档名=='':
        报错('错误：--profile 需要一个名字')
    return 解析启动调用(配置档名,补丁 or [],转储配置=转储配置,
        转储默认配置=转储默认配置,应用参数=剩余)


################################ 配置档与转储 ################################

def 配置档路径(名):
    '配置目录里的 cordis.yml 或同名 cordis.json。没有这份文件，加载器挂不上组合包'
    from .源码.启动.app启动.配置档 import 解析配置目录,配置文件路径
    路径=配置文件路径(解析配置目录(名))
    if not os.path.isfile(路径):
        报错('错误：配置档 '+名+' 没有 cordis.yml 或 cordis.json，加载器树无法挂上')
    return 路径


def 读补丁(路径列表):
    '把 --patch 文件收成加载器补丁'
    from .源码.启动.app启动 import 加载覆盖补丁
    补丁=[]
    for 路径 in 路径列表:
        补丁.extend(加载覆盖补丁('pydsh',路径))
    return 补丁


def 跑配置(调用):
    '按配置档的 cordis.yml 启动同一棵加载器树'
    from .源码.启动.app启动 import 启动
    启动('pydsh',配置档路径(调用.配置档名),读补丁(调用.补丁 or []))


def 跑转储(调用):
    '打印配置档会挂上的条目。没有用户补丁时原样打印 cordis.yml'
    from .源码.启动.app启动 import 渲染配置转储
    配置路径=配置档路径(调用.配置档名)
    补丁文件=调用.补丁 or []
    if 调用.仅默认层 or len(补丁文件)==0:
        with open(配置路径,encoding='utf-8') as 文件:
            sys.stdout.write(文件.read())
        return
    层=[{'label':os.path.basename(路径),'patches':读补丁([路径])} for 路径 in 补丁文件]
    sys.stdout.write(渲染配置转储('pydsh',配置路径,层))


################################ 入口 ################################

def 打印启动器帮助():
    '打印用法后退出'
    sys.stdout.write(
        '用法: dsh [选项] [参数...]\n'
        'dsh 启动一个 DeepSeek Harness 配置档：按顺序叠加插件包补丁层，再盖上你自己的覆盖。\n'
        '被启动配置档的应用参数见 dsh --profile <名称> --help\n'
        +帮助示例
    )
    raise SystemExit(0)


def main():
    'web 交给网页插件；tui 进终端；配置档走加载器'
    令牌=sys.argv[1:]
    if len(令牌)>0 and 令牌[0]=='web':
        from .源码.组合包.web应用.启动 import 启动网页
        启动网页(令牌[1:])#--debug 由 web 自己的旗标表解析，入口只负责转发
        return
    if len(令牌)>0 and 令牌[0]=='tui':
        from .源码.组合包.TUI应用.启动 import 启动TUI,解析tui参数
        工作根,恢复会话号=解析tui参数(令牌[1:])
        启动TUI(工作根,恢复会话号)
        return
    调用=解析dsh命令行参数(令牌)
    if 调用.模式=='profile':
        跑配置(调用)
        return
    if 调用.模式=='dump-config':
        跑转储(调用)
        return
    if 调用.模式=='plugin':
        报错('错误：plugin 子命令还没有安装器')
    报错('错误：无法处理的启动方式 '+str(调用.模式))


if __name__ in {'__main__','__mp_main__'}:
    main()
