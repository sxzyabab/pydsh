import re
from dataclasses import dataclass as 数据类,field as 字段
from ...启动.插件装载 import npmmirror注册表,规范化注册表
from .异常 import 远程应答错误

__all__=[
    '官方选择','安装状态','装载快照','刷新最短秒','短名前缀','变化事件',
    '服务结果','注册表键','提供的注册表','是否安装待决','镜像恢复注册表','已问镜像',
    '行键','排序键','失败提示','结算运行表','新空闲','再规格',
]

官方选择={'kind':'offered','registry':None}
变化事件='plugin-manager/ui-changed'


@数据类
class 安装状态:
    '安装对话框的一份状态。宿主应答原样保存在对象字段里'
    打开:bool=False
    规格:str=''
    注册表组:object=None
    注册表:object=None
    注册表展开:bool=False
    注册表错误:bool=False
    尝试:object=None
    阶段:str='idle'
    输入错误:object=None
    主体:object=None
    运行表:list=字段(default_factory=list)
    详情展开:bool=False
    已安装:object=None
    已安装版本:object=None
    需重启:bool=False
    失败:object=None
    已允许构建:list=字段(default_factory=list)
    启用中:bool=False
    请求标识:object=None
    已确认:object=None
    镜像恢复:bool=False
    重启原因:object=None


@数据类
class 装载快照:
    '插件装载控制的一次完整状态'
    状态:str='idle'
    刷新状态:str='idle'
    包表:list=字段(default_factory=list)
    忙碌表:list=字段(default_factory=list)
    提示:object=None
    安装:安装状态=字段(default_factory=安装状态)
    待确认卸载:object=None
    高亮:object=None


刷新最短秒=0.4
短名前缀=re.compile(r'^dsh-(?:host-|client-)?')

def 服务结果(调用):
    '把本树服务的返回收成界面沿用的 ok 信封'
    try:
        值=调用()
    except Exception as 错误:
        if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
            return {'ok':False,'error':{'code':错误.code,'message':错误.message}}
        return {'ok':False,'error':{'message':str(错误)}}
    return {'ok':True,'value':值}

def 注册表键(注册表,已解析):
    '比较用的注册表键。pnpm 自有配置代表它所命名的地址'
    网址=已解析 if 注册表 is None else 注册表
    if 网址 is None:
        return ''
    try:
        return 规范化注册表(网址)
    except Exception:
        return 网址

def 提供的注册表(注册表组):
    '对话框列出的源：Host 的第一源、回退，以及 pnpm 自有，各一次'
    提供=[]
    键列=[]
    列=[]
    if 注册表组 is not None:
        列.append(注册表组['registry'])
        for 项 in 注册表组['fallbackRegistries']:
            列.append(项)
    列.append(None)
    已解析=None if 注册表组 is None else 注册表组.get('resolved')
    for 注册表 in 列:
        键=注册表键(注册表,已解析)
        if 键 in 键列:
            continue
        提供.append(注册表)
        键列.append(键)
    return 提供

def 是否安装待决(阶段):
    '安装是否仍由 Host 拥有'
    return 阶段 in ('starting','running','cancelling','applying','unconfirmed')

def 镜像恢复注册表(安装):
    '确认过的 GitHub 连接失败后，给出已配置的大陆镜像。没有这项恢复时返回缺席'
    if 安装.已确认 is not None:
        return '缺席'
    if 安装.阶段!='failed':
        return '缺席'
    失败=安装.失败
    if 失败 is None or 失败.get('failedAt')!='spec-host':
        return '缺席'
    if 失败.get('kind') not in ('network','timeout'):
        return '缺席'
    主体=安装.主体
    主机=None if 主体 is None else 主体.get('host')
    if not isinstance(主机,str):
        return '缺席'
    主机=主机.lower().split(':')[0]
    if 主机!='github.com' and not 主机.endswith('.github.com'):
        return '缺席'
    已解析=None if 安装.注册表组 is None else 安装.注册表组.get('resolved')
    for 注册表 in 提供的注册表(安装.注册表组):
        if 注册表键(注册表,已解析)==npmmirror注册表:
            return 注册表
    return '缺席'

def 已问镜像(安装):
    '当前选择是否已经先问 npmmirror'
    选择=安装.注册表
    网址=选择['url'].strip() if 选择['kind']=='custom' else 选择['registry']
    已解析=None if 安装.注册表组 is None else 安装.注册表组.get('resolved')
    return 注册表键(网址,已解析)==npmmirror注册表

def 行键(入口标识):
    '忙碌表里一行占用的键'
    return 'row:'+入口标识

def 排序键(包):
    '人读短名，卡片不因启停改位置'
    名称=包['name']
    if 名称.startswith('@'):
        无作用域=名称[名称.find('/')+1:]
    else:
        无作用域=名称
    return 短名前缀.sub('',无作用域)

def 失败提示(错误,主体,序号):
    '抛出的失败变成提示。拒绝保留码，其余保留原文'
    if isinstance(错误,远程应答错误):
        码=错误.码
        不兼容=错误.不兼容
        原因=错误.原因
    elif isinstance(错误,Exception):
        码=None
        不兼容=None
        原因=str(错误)
    else:
        码=None
        不兼容=None
        原因=str(错误)
    提示={'kind':'failed','reason':原因,'action':主体['action'],'seq':序号}
    if 码 is not None:
        提示['code']=码
    if 不兼容 is not None:
        提示['incompatible']=不兼容
    if 'packageName' in 主体:
        提示['packageName']=主体['packageName']
    return 提示

def 结算运行表(运行表,退出码):
    '仍开放的运行记上退出码'
    结果=[]
    for 运行 in 运行表:
        if 'exitCode' in 运行:
            结果.append(运行)
        else:
            结果.append({**运行,'exitCode':退出码})
    return 结果

def 新空闲():
    '一份不与模板共享列表的空闲安装'
    return 安装状态(注册表=官方选择)

def 再规格(安装):
    '回到规格输入。规格和注册表留下，运行结果丢掉'
    下一=安装状态(
        打开=安装.打开,
        规格=安装.规格,
        注册表组=安装.注册表组,
        注册表=安装.注册表,
    )
    if 安装.主体 is not None and 'selection' in 安装.主体:
        下一.主体=安装.主体
    下一.镜像恢复=安装.镜像恢复
    下一.已确认=安装.已确认
    return 下一
