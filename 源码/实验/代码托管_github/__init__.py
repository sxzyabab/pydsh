'为代码托管注册表登记 GitHub 提供方，通过宿主上的 GitHub CLI 读取拉取请求'
import json,re
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否正安全整数
from .命令行 import 建立运行器
from .提供方 import 做成字典
from . import 网址,查询,评审

__all__=['代码托管_github插件','配置']

默认命令='gh'
默认宿主=['github.com']
默认超时毫秒=30000
默认输出字节=8388608
宿主正则=re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:[0-9]+)?$',re.I)

def 读取字段(数据,字段名,缺省):
    '缺席用缺省。显式给出的值交给后面的校验'
    if 字段名 not in 数据:
        return 缺省
    return 数据[字段名]

class 配置模式:
    'gh 可执行文件、服务的宿主，以及单次调用的时限和输出上限'
    def 校验数据(自身,数据=None):
        '补上默认值。空命令、空宿主、非法宿主名和越界限额在加载时拒绝'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('forge-github 配置必须是对象')
        命令=读取字段(数据,'ghCommand',默认命令)
        if not isinstance(命令,str) or len(命令.strip())==0:
            raise ValueError('forge-github：ghCommand 不能为空')
        宿主=读取字段(数据,'hosts',默认宿主)
        if not isinstance(宿主,list) or len(宿主)==0:
            raise ValueError('forge-github：hosts 必须至少列出一个主机')
        for 一项 in 宿主:
            if not isinstance(一项,str) or 宿主正则.fullmatch(一项) is None:
                raise ValueError('forge-github: invalid host '+json.dumps(一项,ensure_ascii=False))
        超时=读取字段(数据,'timeoutMs',默认超时毫秒)
        if isinstance(超时,bool) or not 是否正安全整数(超时) or 超时>定时器延迟上限毫秒:
            raise ValueError('forge-github：timeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
        上限=读取字段(数据,'maxOutputBytes',默认输出字节)
        if isinstance(上限,bool) or not 是否正安全整数(上限):
            raise ValueError('forge-github：maxOutputBytes 必须是正的安全整数')
        return {'ghCommand':命令,'hosts':list(宿主),'timeoutMs':int(超时),'maxOutputBytes':int(上限)}

配置=配置模式()

class 代码托管_github插件:
    '校验配置后向代码托管注册 GitHub 提供方'
    依赖=['forge']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        部署配置=配置.校验数据(配置值)
        上下文.forge.注册(做成字典(建立运行器(部署配置),部署配置['hosts'],部署配置['maxOutputBytes']))

default=代码托管_github插件
