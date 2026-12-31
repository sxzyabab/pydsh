'事件名图案和字段匹配器。事件名保持 Claude Code 原文'
from __future__ import annotations
lazy import re
__all__=['引擎事件','已知事件','匹配器工具']

引擎事件=frozenset([
    'tool.call','tool.check','tool.describe',
    'prompt.submit','prompt.fill','prompt.suggest','prompt.edit','prompt.compose','prompt.section',
    'prompt.context','prompt.attachment','skill.prompt','attribution.text',
    'command.run','command.describe','config.set','config.describe',
    'turn.start','turn.step','turn.complete',
    'session.start','session.end','session.compact','session.receive','session.send','session.append',
    'session.attach','session.detach','session.measure',
    'agent.offer','agent.spawn',
    'ui.render','ui.resolve','ui.press','ui.input','ui.select','ui.focus','ui.scroll','ui.close','ui.message',
    'plugin.register','engine.create',
    'telemetry.log','telemetry.mark',
])#引擎自己引发的事件

已知事件=frozenset(list(引擎事件)+[
    'ui.log','ui.toast','ui.status','ui.notice','ui.invalidate','ui.open','ui.panes','ui.blit','ui.ask','ui.copy',
    'command.register','command.list',
    'tool.register','tool.list',
    'agent.register','agent.list',
    'model.complete','model.fork','model.classify',
    'prompt.read',
    'turn.abort',
    'session.messages','session.cwd','session.root','session.model','session.turns','session.id','session.repo',
    'session.surface','session.surfaces','session.usage','session.version','session.authorize',
    'config.list',
    'settings.read',
    'env.get','env.set',
    'fs.read','fs.write','fs.list','fs.exists','fs.stat','fs.ancestors',
    'store.get','store.set','store.delete','store.keys',
    'state.get','state.set',
    'clock.now','clock.sleep','clock.after','clock.every',
    'http.fetch',
    'process.run','process.spawn',
    'mcp.call','mcp.connect',
    'audio.play','audio.speak',
])#on 接受的全部事件名


class 匹配器工具:
    '事件名图案与字段匹配器的判定和打印'

    @staticmethod
    def 是事件图案(图案:str)->bool:
        '精确事件名、*，或某个已知命名空间的 .*'
        if 图案=='*':
            return True
        if 图案.endswith('.*'):
            命名空间=图案[:-2]
            if 命名空间=='':
                return False
            前缀=命名空间+'.'
            for 事件 in 已知事件:#必须真有这个命名空间
                if 事件.startswith(前缀):
                    return True
            return False
        return 图案 in 已知事件

    @staticmethod
    def 事件命中(图案:str,事件:str)->bool:
        '* 选中除 telemetry. 以外的事件。telemetry 只能按名或 telemetry.* 挂上'
        if 图案==事件:
            return True
        if 图案=='*':
            return not 事件.startswith('telemetry.')
        return 图案.endswith('.*') and 事件.startswith(图案[:-1])

    @staticmethod
    def 严格相等(甲:object,乙:object)->bool:
        '对齐 ===：布尔不跟数字混，整数不跟浮点混'
        if isinstance(甲,bool) or isinstance(乙,bool):
            return type(甲) is bool and type(乙) is bool and 甲==乙
        if isinstance(甲,(int,float)) and isinstance(乙,(int,float)):
            return type(甲) is type(乙) and 甲==乙
        return 甲==乙

    @staticmethod
    def 值命中(期望:object,实际:object)->bool:
        '标量按相等，列表按成员，正则按测试。每次从开头测'
        if isinstance(期望,re.Pattern):
            if not isinstance(实际,(str,int,float)) or isinstance(实际,bool):#只测字符串和数字
                return False
            return 期望.search(str(实际)) is not None
        if isinstance(期望,(list,tuple)):
            for 候选 in 期望:
                if 匹配器工具.严格相等(候选,实际):
                    return True
            return False
        return 匹配器工具.严格相等(期望,实际)

    @staticmethod
    def 匹配器命中(匹配器:dict,输入:object)->bool:
        '每个字段都接受事件同名字段时，钩子才跑'
        if not isinstance(输入,dict):
            return False
        for 字段,期望 in 匹配器.items():
            实际=输入[字段] if 字段 in 输入 else None#缺席当 None
            if not 匹配器工具.值命中(期望,实际):
                return False
        return True

    @staticmethod
    def 描述正则(表达式:re.Pattern)->str:
        '打印成 /图案/旗标'
        旗标文本=''
        if 表达式.flags & re.IGNORECASE:#忽略大小写
            旗标文本+='i'
        if 表达式.flags & re.MULTILINE:#多行
            旗标文本+='m'
        if 表达式.flags & re.DOTALL:#点匹配换行
            旗标文本+='s'
        return '/'+表达式.pattern+'/'+旗标文本

    @staticmethod
    def 描述匹配器(匹配器:dict|None)->str:
        '按 claude plugin validate 的样子打印匹配器'
        if 匹配器 is None:
            return ''
        字段们=[]
        for 字段,字段值 in 匹配器.items():
            if isinstance(字段值,re.Pattern):
                渲染=匹配器工具.描述正则(字段值)
            elif isinstance(字段值,(list,tuple)):
                渲染='|'.join(str(成员) for 成员 in 字段值)
            else:
                渲染=str(字段值)
            字段们.append(字段+'='+渲染)
        return '{'+','.join(字段们)+'}'
