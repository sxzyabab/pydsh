'为代码托管注册表登记 GitLab 提供方，通过宿主上的 GitLab CLI 读取合并请求'
import json,re
from ...工具.超时 import 定时器延迟上限毫秒
from ...基础设施.通用工具 import 是否正安全整数
from .写入与评审.命令行 import 建立运行器
from .提供方与接口.提供方 import 做成字典
from . import 提供方与接口,读取,写入与评审,支撑

__all__=[
    '代码托管_gitlab插件','配置',
    '提供方与接口','读取','写入与评审','支撑',
]

默认命令='glab'
默认宿主=['gitlab.com']
默认超时毫秒=30000
默认输出字节=8388608
默认评审线程=1000
默认提交数=250
默认状态批=2
默认并发=4
默认缓存字节=16777216
宿主正则=re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:[0-9]+)?$',re.I)
正整数字段=(
    'maxOutputBytes','maxReviewThreads','maxCommits',
    'statusBatchSize','maxConcurrentRequests','maxCachedVersionBytes',
)

def 读取字段(数据,字段名,缺省):
    '缺席用缺省。显式给出的值交给后面的校验'
    if 字段名 not in 数据:
        return 缺省
    return 数据[字段名]

class 配置模式:
    'glab 可执行文件、服务的宿主，以及读取与缓存限额'
    def 校验数据(自身,数据=None):
        '补上默认值。空命令、空宿主、非法宿主名和越界限额在加载时拒绝'
        #命令、宿主和超时先校验，空的或越界就拒绝
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('forge-gitlab 配置必须是对象')
        命令=读取字段(数据,'glabCommand',默认命令)
        if not isinstance(命令,str) or len(命令.strip())==0:
            raise ValueError('forge-gitlab：glabCommand 不能为空')
        宿主=读取字段(数据,'hosts',默认宿主)
        if not isinstance(宿主,list) or len(宿主)==0:
            raise ValueError('forge-gitlab：hosts 必须至少列出一个主机')
        for 一项 in 宿主:
            if not isinstance(一项,str) or 宿主正则.fullmatch(一项) is None:
                raise ValueError('forge-gitlab: invalid host '+json.dumps(一项,ensure_ascii=False))
        超时=读取字段(数据,'timeoutMs',默认超时毫秒)
        if isinstance(超时,bool) or not 是否正安全整数(超时) or 超时>定时器延迟上限毫秒:
            raise ValueError('forge-gitlab：timeoutMs 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
        #限额字段补默认后再要求正整数
        结果={
            'glabCommand':命令,
            'hosts':list(宿主),
            'timeoutMs':int(超时),
            'maxOutputBytes':int(读取字段(数据,'maxOutputBytes',默认输出字节)),
            'maxReviewThreads':int(读取字段(数据,'maxReviewThreads',默认评审线程)),
            'maxCommits':int(读取字段(数据,'maxCommits',默认提交数)),
            'statusBatchSize':int(读取字段(数据,'statusBatchSize',默认状态批)),
            'maxConcurrentRequests':int(读取字段(数据,'maxConcurrentRequests',默认并发)),
            'maxCachedVersionBytes':int(读取字段(数据,'maxCachedVersionBytes',默认缓存字节)),
        }
        for 字段名 in 正整数字段:
            值=结果[字段名]
            if isinstance(值,bool) or not 是否正安全整数(值):
                raise ValueError('forge-gitlab：'+字段名+' 必须是正的安全整数')
        return 结果

配置=配置模式()

class 代码托管_gitlab插件:
    '校验配置后向代码托管注册 GitLab 提供方'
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
        限额={
            'maxOutputBytes':部署配置['maxOutputBytes'],
            'maxReviewThreads':部署配置['maxReviewThreads'],
            'maxCommits':部署配置['maxCommits'],
            'statusBatchSize':部署配置['statusBatchSize'],
            'maxConcurrentRequests':部署配置['maxConcurrentRequests'],
            'maxCachedVersionBytes':部署配置['maxCachedVersionBytes'],
        }
        上下文.forge.注册(做成字典(建立运行器(部署配置),部署配置['hosts'],限额))

default=代码托管_gitlab插件
