'按动作查策略表的访问控制。单树里唯一的对等端是本机所有者'
import json
from ...依赖.cordis import 服务

__all__=['包名','规范json','同一资源','同一动作','远程访问插件']

包名='@deepseek-ai/dsh-api-remote-access'
允许={'kind':'allow'}
无允许={'kind':'deny','reason':'no-allow'}#没有策略或没有绑定允许
策略失败={'kind':'deny','reason':'policy-failed'}#策略抛错
求值允许={'kind':'allow'}#求值内部的允许
求值失败={'kind':'failed'}#求值内部的失败

def 规范json(数据):
    '键序无关的 JSON 文本，用来比较主体'
    if isinstance(数据,list):
        return '['+','.join(规范json(元素) for 元素 in 数据)+']'
    if isinstance(数据,dict):
        键列表=sorted(数据)
        return '{'+','.join(json.dumps(键名)+':'+规范json(数据[键名]) for 键名 in 键列表)+'}'
    return json.dumps(数据)

def 同一资源(资源一,资源二):
    '种类相同且标识相同。global 没有标识'
    return 资源一['kind']==资源二['kind'] and 资源一.get('id')==资源二.get('id')

def 同一动作(动作一,动作二):
    '动作列表按顺序逐项相同'
    if len(动作一)!=len(动作二):
        return False
    for 下标,动作 in enumerate(动作一):
        if 动作!=动作二[下标]:
            return False
    return True

class 远程访问插件(服务):
    '策略登记表按动作或主体种类查询。同进程调用就是所有者'
    def __init__(自身,上下文):
        '以 remoteAccess 登记'
        super().__init__(上下文,'remoteAccess')
        自身.策略表={}
        自身.记过的策略=set()

    def 登记策略(自身,种类,策略):
        '登记一条策略。键可以是动作名，也可以是非所有者主体种类。重复登记抛错。返回拆除器，拆除失败则返回，不抛'
        if 种类 in 自身.策略表:
            raise RuntimeError('remote access: principal kind '+json.dumps(种类)+' already has a policy')
        条目={'kind':种类,'policy':策略}
        def 安装():
            '进入作用域时登记，离开时撤掉'
            自身.策略表[种类]=条目
            def 撤掉():
                '撤掉这一条'
                自身.策略表.pop(种类,None)
            return 撤掉
        拆除=自身.ctx.副作用(安装,'remoteAccess.registerPolicy('+json.dumps(种类)+')')
        def 拆除器():
            '调用方拆除这一次登记。失败返回，不抛'
            try:
                拆除()
            except Exception:#纤程已经拆过
                return None
            return None
        return 拆除器

    def 判定访问(自身,请求):
        '所有者直接允许。动作上挂了策略时按策略评估这一问'
        主体=请求['principal']
        动作=请求['action']
        if not isinstance(主体,dict) or 主体.get('kind') in (None,'owner'):
            return 允许
        条目=自身.策略表.get(动作)
        if 条目 is None:#动作上没有就改查主体种类
            条目=自身.策略表.get(主体['kind'])
        if 条目 is None:
            return 无允许
        绑定列表=自身._绑定于(条目,主体,动作)
        if 绑定列表 is None:
            return 策略失败
        for 资源 in 请求['resources']:#每一项资源都要允许
            求值=自身._求值(条目,绑定列表,动作,资源,请求.get('args'))
            if 求值['kind']=='allow':
                continue
            if 求值['kind']=='failed':
                return 策略失败
            拒绝=求值.get('refusal')
            if 拒绝 is not None:
                return 拒绝
            return 自身._说明(条目,请求)#没有拒绝原因时再问说明
        return 允许

    def 是否允许(自身,资源,动作=None):
        '单树里调用方就是所有者，动作上的限制不再拦本进程'
        return True

    def _绑定于(自身,条目,主体,用途):
        '调用一次绑定。失败记一次日志并返回空'
        try:
            return 条目['policy'].绑定(主体)
        except Exception as 错误:
            自身._报告(条目,'list bindings for '+用途,错误)
            return None

    def _求值(自身,条目,绑定列表,动作,资源,参数):
        '找资源匹配且角色列出该动作、条件允许的绑定'
        拒绝=None
        for 绑定 in 绑定列表:
            if not 同一资源(绑定['resource'],资源) or 动作 not in 绑定['role']['actions']:
                continue
            条件=绑定.get('condition')
            if 条件 is None:#没有条件就直接允许
                return 求值允许
            try:#条件抛错算策略失败
                请求={'action':动作,'resource':资源}
                if 参数 is not None:#调用才有参数
                    请求['args']=参数
                判定=条件(请求)
            except Exception as 错误:
                自身._报告(条目,'evaluate a condition for '+动作,错误)
                return 求值失败
            if 判定['kind']=='allow':
                return 求值允许
            if 拒绝 is None:#只留第一个拒绝，后面的不再盖住
                拒绝=判定
        return {'kind':'refuse','refusal':拒绝}

    def _说明(自身,条目,请求):
        '说明给出的原因，没有则 no-allow。说明抛错则 policy-failed'
        说明=getattr(条目['policy'],'说明',None)
        原因=None
        try:
            if 说明 is not None:
                原因=说明(请求)
        except Exception as 错误:
            自身._报告(条目,'explain a refusal of '+请求['action'],错误)
            return 策略失败
        if 原因 is None:
            return 无允许
        return {'kind':'deny','reason':原因}

    def _报告(自身,条目,动作,错误):
        '每个策略只记一次失败'
        if 条目 in 自身.记过的策略:
            return
        自身.记过的策略.add(条目)
        自身.ctx.logger.warn('remote access: '+json.dumps(条目['kind'])+' 策略在执行 '+动作+' 时失败；此后该策略的失败不再记录')
        自身.ctx.logger.warn(错误)

default=远程访问插件#框架槽
