'生成模式、包反射、调用定义与远程依赖提供方的运行时注册表'
import json
from ...依赖.cordis import 服务
from .注册表键 import (
    拼模式键,拼包面键,拼端点,拒绝,校验段,匹配过滤,物化模式,挂寿命,引用相同才删,
)
from .描述符仓 import 描述符仓,本地注册视图
from .各仓 import 远程仓,查找仓,上下文仓,资源仓

__all__=[
    '拼模式键','拼包面键','拼端点','Typert注册表',
]

class Typert注册表(服务):
    '生成模式、包反射、调用定义与远程依赖提供方的注册表'
    def __init__(自身,上下文,配置=None):
        '构造各仓。类插件会传入配置，本服务没有配置'
        super().__init__(上下文,'typert')

        def 报告(变更,错误):
            '观察者失败时写警告'
            上下文.日志.警告(f'类型化远程调用：{变更["kind"]} 的观察者 "{变更["key"]}" 失败')
            上下文.日志.警告(错误)

        自身.模式表={}
        自身.包表={}
        自身.本地仓=描述符仓('local',报告)
        自身.远程仓=远程仓(描述符仓('remote',报告))
        自身.查找仓=查找仓(报告)
        自身.上下文仓=上下文仓(报告)
        自身.资源仓=资源仓(报告)

    @property
    def local(自身):
        '当前环境的调用定义'
        上下文=自身.所属上下文

        def 订阅本地(监听器):
            return 自身.本地仓.订阅(上下文,监听器)

        return 本地注册视图(自身.本地仓.取,自身.本地仓.曾见,自身.本地仓.列出,订阅本地)

    @property
    def remotes(自身):
        '消费方选定的远程定义'
        return 自身.远程仓.视图(自身.所属上下文)

    @property
    def lookups(自身):
        '宿主对象查找提供方'
        return 自身.查找仓.视图(自身.所属上下文)

    @property
    def contexts(自身):
        '宿主与客户端 Context 适配器'
        return 自身.上下文仓.视图(自身.所属上下文)

    @property
    def resources(自身):
        '资源种类的默认线路字段'
        return 自身.资源仓.视图(自身.所属上下文)

    def register(自身,贡献):
        '重复的包-面身份、模式、调用 id 或端点会使整批拒绝'
        包记录=自身.校验包(贡献)
        模式记录列表=自身.校验模式(贡献)
        调用列表=贡献['invocations']
        自身.本地仓.校验(调用列表)
        拥有者={}
        模式表=自身.模式表
        包表=自身.包表
        本地仓=自身.本地仓

        def 装上():
            包表[包记录['key']]=包记录
            for 记录 in 模式记录列表:
                模式表[记录['key']]=记录
            本地仓.提交(拥有者,调用列表)

        def 拆掉():
            引用相同才删(包表,包记录['key'],包记录)
            for 记录 in 模式记录列表:
                引用相同才删(模式表,记录['key'],记录)
            本地仓.撤回(拥有者,调用列表)

        return 挂寿命(自身.所属上下文,'typert.register()',装上,拆掉)

    def get(自身,键):
        '缺席为 None'
        记录=自身.模式表.get(键)
        if 记录 is None:
            return None
        return 物化模式(记录)

    def resolve(自身,键):
        '键畸形、包面缺席、或该模式未被贡献时抛出'
        记录=自身.模式表.get(键)
        if 记录 is not None:
            return 物化模式(记录)
        井号=键.find('#')
        if 井号<=0 or 井号==len(键)-1:
            拒绝(f'类型化远程调用：模式键 "{键}" 必须是 "包名#名称"')
        包名=键[:井号]
        名称=键[井号+1:]
        if any(候选['package']==包名 for 候选 in 自身.包表.values()):
            拒绝(f'类型化远程调用：无法解析 "{键}"，包 "{包名}" 已登记但没有名为 "{名称}" 的模式')
        拒绝(f'类型化远程调用：无法解析 "{键}"，包 "{包名}" 没有已登记的贡献')

    def list(自身,过滤=None):
        '按注册顺序枚举活模式'
        if 过滤 is None:
            过滤={}
        return [物化模式(记录) for 记录 in 自身.模式表.values() if 匹配过滤(记录,过滤)]

    def getPackage(自身,包名,面='host'):
        '缺席为 None'
        return 自身.包表.get(拼包面键(包名,面))

    def listPackages(自身,过滤=None):
        '按注册顺序枚举'
        if 过滤 is None:
            过滤={}
        return [记录 for 记录 in 自身.包表.values() if 匹配过滤(记录,过滤)]

    def toJSONSchema(自身,键,参数=None):
        '把一条活模式投影为 JSON Schema，不缓存结果'
        模式=自身.resolve(键)['schema']
        if 参数 is None:
            return 模式.toJSONSchema()
        return 模式.toJSONSchema(参数)

    def 校验包(自身,贡献):
        '面必须是 host 或 client'
        校验段('包名',贡献['package'])
        面=贡献['face']
        if 面!='host' and 面!='client':
            拒绝(f'类型化远程调用：面 {json.dumps(面,ensure_ascii=False)} 只能是 host 或 client')
        键=拼包面键(贡献['package'],面)
        if 键 in 自身.包表:
            拒绝(f'类型化远程调用：包面 "{键}" 已经登记')
        return {'package':贡献['package'],'face':面,'key':键,'model':贡献['model']}

    def 校验模式(自身,贡献):
        '本批或已登记冲突则拒绝'
        记录列表=[]
        本批=set()
        for 模式 in 贡献['schemas']:
            校验段('模式名',模式['name'])
            if not callable(模式.get('create')):
                拒绝(f'类型化远程调用：模式 "{模式["name"]}" 没有 create 工厂')
            键=拼模式键(贡献['package'],模式['name'])
            if 键 in 本批 or 键 in 自身.模式表:
                拒绝(f'类型化远程调用：模式 "{键}" 已经登记')
            本批.add(键)
            记录列表.append({**模式,'package':贡献['package'],'face':贡献['face'],'key':键})
        return 记录列表
