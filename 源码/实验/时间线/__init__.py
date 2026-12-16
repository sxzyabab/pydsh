'时间线插件。一个进程里改会话计划；界面在同包的 ui_ 文件里，包根只装宿主半边'
from . import 异常
from .异常 import 时间线错误,时间线插件冲突
from .策略 import 策略,默认,周期
from .策略.策略 import 配置标识
from ...配置.配置 import 设置命名空间,安装设置段
from .策略 import 配置 as 配置模块
from .策略.配置 import 实时配置
from .记录 import 记录,协议
from .任务 import 任务,回执,检查点
from .协作 import 控制,委派
from .协作.委派 import 计划归属,安装委派
from .存储 import 存储,投影
from .存储.存储 import 时间线存储
from .存储.投影.投影 import 登记投影
from .报告 import 报告,提示,摘要
from .报告.报告 import 安装报告
from .工具 import 工具
from .工具.工具 import 安装工具
from .接入 import 命令,引导,提醒
from .接入.命令 import 安装命令
from .接入.引导 import 安装引导
from .接入.提醒 import 安装提醒
from . import 动作,客户端插件,样式_时间线
from . import 外观,时间,详情,面板

__all__=[
    '时间线插件',
    '异常','策略','默认','周期','记录','任务','控制','回执','检查点','投影','协议',
    '提示','配置模块','存储','摘要','工具','委派','命令','引导','提醒','报告',
    '动作','客户端插件',
]

#宿主半边只装工具、投影与命令。界面半边在同包的 ui_ 文件里，由界面入口单独引入

class 时间线插件:
    '给这个组合的智能体装上任务树、报告和侧栏。独立的旧插件还在时拒绝启动'
    依赖=['agents','sessions','sessionProjections','tools','llm','systemPrompt']
    Config=配置模块.配置

    def __init__(自身,上下文,输入=None):
        '记下上下文与装载器交来的那份配置'
        自身.上下文=上下文
        自身.输入=输入

    def 初始化(自身):
        上下文=自身.上下文
        输入=自身.输入
        配置=配置模块.配置
        _拒绝并存(上下文)

        def 读取语言():
            '任务和报告跟随的界面语言固定为中文'
            return 'zh'

        def 设置语言(语言):
            '不再根据区域设置切换语言'
            return None

        实时输入=输入

        def 读取入口():
            '装载器交来的那份配置就是基线'
            return 输入

        def 设置读取源(读取源):
            '设置段登记之后，改按设置作用域的当前值读'
            nonlocal 实时输入
            实时输入=读取源

        def 当前实时输入():
            '实时配置每次读取都问这里'
            return 实时输入

        def 变更时():
            '时间线没有需要按设置重建的派生对象'
            return None

        安装设置段(上下文,设置命名空间(配置标识),配置,输入,{
            'setSource':设置读取源,
            'onChange':变更时,
        })

        实时=实时配置(当前实时输入,读取语言)
        读取=登记投影(上下文)
        时间线存储(上下文,读取,实时,设置语言)
        安装工具(上下文,实时,上下文.timeline)
        拥有=计划归属(上下文)
        安装委派(上下文,拥有)
        安装命令(上下文,上下文.timeline)
        安装引导(上下文,实时,上下文.timeline,拥有)
        安装提醒(上下文,实时,上下文.timeline,拥有)
        安装报告(上下文,实时,上下文.timeline,拥有)
        #界面在同包 ui_ 文件里，包根不导入；否则宿主半边会连带依赖 pywebbridge

default=时间线插件


def _拒绝并存(上下文):
    '旧的独立时间线插件还启用时，实验版不能再挂一份'
    加载器=getattr(上下文,'加载器',None)
    if 加载器 is None:
        加载器=上下文.获取服务('loader',False)
    if 加载器 is None or not hasattr(加载器,'entries'):
        return
    for 条目 in 加载器.entries():
        if 条目.已禁用:
            continue
        名字=条目.选项.get('name') or ''
        if 名字.startswith('cordis:'):
            名字=名字[len('cordis:'):]
        if 名字=='@magolor/dsh-timeline':
            raise 时间线插件冲突('启用实验时间线之前，先关掉独立的时间线插件。')
