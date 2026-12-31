'把场景表注册为可运行用例表，并在回放/录制/刷新时做全部比较'
from __future__ import annotations
lazy import json,os,re
lazy from .测试架 import 运行场景
lazy from .清单 import 解析快照清单,写入当前会话夹具
lazy from .身份 import 脱敏会话快照标识
lazy from .工作区 import 捕获期望工作区快照
lazy from .会话文件 import 会话夹具文件名,会话头版本
lazy from .归一化 import (
    归一化会话快照列表,归一化标准输出,
    擦除会话快照,擦除系统提示词,擦除工具模式,令牌化会话夹具工作目录,
)
lazy from .套件断言 import (
    系统提示词快照,工具模式快照,视窗标准输出快照,
    子工具模式快照,子系统提示词快照,
    断言相等,断言真,断言大于,读取文本,写入文本,
    场景是否跳过,标准输出期望变体,主张共享快照,断言唯一快照内容,
    列出会话夹具,夹具上下文,
)
lazy from .套件快照 import (
    钉住头载荷,从头取工具模式,归一化头事件,归一化系统提示词,归一化工具模式,
    系统提示词先于请求,格式化工具模式快照,解析工具模式快照,恢复钉住工具模式,
    格式化系统提示词快照,解析系统提示词快照,初始系统提示词快照,断言子系统提示词快照,头变更计数,
)
lazy from .套件刷新 import 未知工具调用标识,刷新夹具替换,稳定夹具消息标识,稳定刷新日志
lazy from .异常 import 会话快照错误

__all__=['定义ACP快照套件','类名']

def 类名(场景:dict)->str:
    '场景所属头组合类'
    return 场景.get('headerClass') or 'default'

def 定义ACP快照套件(选项:dict)->dict:
    '把场景表注册为可运行用例表'
    # 场景名不能重复。钉头专用字段只允许出现在钉住请求头的场景里
    智能体=选项['agent']
    快照目录=选项['snapshotsDir']
    场景列表=选项['scenarios']
    模式=选项['mode']
    有Pwsh=选项.get('hasPwsh')
    录制中=模式=='record'
    刷新中=模式=='refresh'
    子模式='record' if 录制中 else 'replay'
    按名={}
    for 场景 in 场景列表:
        if 场景['name'] in 按名:
            raise 会话快照错误(f'acp-snapshot: duplicate scenario name "{场景["name"]}"')
        按名[场景['name']]=场景
        for 字段 in ('systemPromptSource','toolSchemasSource','expectedHeaderChanges','expectedPromptChanges'):
            if 场景.get(字段) is not None and 场景.get('pinsHeader') is not True:
                raise 会话快照错误(f'acp-snapshot：{场景["name"]}.{字段} 只在钉住请求头的场景里有效')

    # 每个头类恰好留一个钉，并解析它引用的提示词和工具来源
    钉按类={}
    for 场景 in 场景列表:
        if 场景.get('pinsHeader') is not True:
            continue
        类=类名(场景)
        if 类 in 钉按类:
            raise 会话快照错误(f'acp-snapshot: header class "{类}" pinned by both {钉按类[类]["name"]} and {场景["name"]}')
        钉按类[类]=场景
    for 场景 in 场景列表:
        if 类名(场景) not in 钉按类:
            raise 会话快照错误(f'acp-snapshot：没有场景钉住类别 "{类名(场景)}" 的请求头内容（{场景["name"]} 需要）')

    def 解析源(钉场景:dict,字段:str,标签:str)->dict:
        '解析钉场景引用的 sidecar 源场景'
        源名=钉场景.get(字段) or 钉场景['name']
        if 源名 not in 按名:
            raise 会话快照错误(f'acp-snapshot: {钉场景["name"]} names unknown {标签} source "{源名}"')
        源=按名[源名]
        if 源.get('pinsHeader') is not True:
            raise 会话快照错误(f'acp-snapshot: {钉场景["name"]} names non-pinning {标签} source "{源名}"')
        if 源.get(字段) is not None and 源.get(字段)!=源['name']:
            raise 会话快照错误(f'acp-snapshot：{钉场景["name"]} 把 {标签} 的来源命名为 "{源名}"，但该来源并不拥有自己的伴随文件')
        计数字段='expectedPromptChanges' if 字段=='systemPromptSource' else 'expectedHeaderChanges'
        if (源.get(计数字段) or 0)!=(钉场景.get(计数字段) or 0):
            raise 会话快照错误(f'acp-snapshot: {钉场景["name"]} and {源名} declare different {计数字段} counts for shared {标签}')
        return 源

    提示词源按类={类:解析源(钉,'systemPromptSource','system-prompt snapshot') for 类,钉 in 钉按类.items()}
    模式源按类={类:解析源(钉,'toolSchemasSource','tool-schema snapshot') for 类,钉 in 钉按类.items()}
    提示词所有者={源['name'] for 源 in 提示词源按类.values()}
    模式所有者={源['name'] for 源 in 模式源按类.values()}
    提示词主张={}
    模式主张={}

    # 场景用例登记完，再补上目录、钉组合和存储是否规范
    用例=[]

    def 运行场景用例(场景:dict)->dict:
        '回放/录制/刷新一个场景并做全部比较'
        # 先读清单和输入，把工作区、子夹具和配置收成一次运行
        if 场景是否跳过(场景,录制中,有Pwsh=有Pwsh):
            return {'skipped':True}
        目录=os.path.join(快照目录,场景['name'])
        清单路径=os.path.join(目录,'snapshot.yml')
        清单=解析快照清单(读取文本(清单路径),清单路径)
        输入=json.loads(读取文本(os.path.join(目录,'input.json')))
        覆盖文件=os.path.join(目录,'replay.override.json')
        工作区=os.path.join(目录,'workspace')
        夹具文件=列出会话夹具(目录) if not 录制中 else []
        子夹具=夹具文件[1:]
        主夹具=夹具文件[0] if 夹具文件 else 会话夹具文件名(0,0)
        比较日志=场景['comparesLog'] if 'comparesLog' in 场景 else (场景.get('hasModelTurn') and 'sessionFormat' not in 清单)
        运行选项={
            'agent':智能体,
            'mode':子模式,
            'fixtureFile':os.path.join(目录,主夹具),
        }
        if 场景.get('env') is not None:
            运行选项['env']=场景['env']
        if os.path.isfile(覆盖文件):
            运行选项['overrideFile']=覆盖文件
        if not 录制中 and 子夹具:
            运行选项['childFiles']=[os.path.join(目录,名) for 名 in 子夹具]
        if os.path.isdir(工作区):
            运行选项['workspaceDir']=工作区
        if 场景.get('prepareWorkspace') is not None:
            运行选项['prepareWorkspace']=场景['prepareWorkspace']
        if 场景.get('workspaceParent') is not None:
            运行选项['workspaceParent']=场景['workspaceParent']
        if 场景.get('configPath') is not None:
            运行选项['configPath']=场景['configPath']
        结果=运行场景(输入,运行选项)

        # 跑完后拒绝未知工具，并备好这份结果的归一化上下文
        for 日志 in 结果['sessionLogs']:
            断言相等(未知工具调用标识(日志['content']),[],f"会话 {日志['id']}：快照场景不得接受 UNKNOWN_TOOL")
        上下文={
            'sessionIds':[
                *([结果['sessionId']] if 结果.get('sessionId') is not None else []),
                *[日志['id'] for 日志 in 结果['sessionLogs']],
            ],
            'cwd':结果['cwd'],
            'cwdAliases':结果.get('cwdAliases') or [],
        }
        子模式钉=set(场景.get('pinsChildToolSchemas') or [])
        子提示钉=set(场景.get('pinsChildSystemPrompts') or [])
        可移植夹具=令牌化会话夹具工作目录 if 'workspaceParent' not in 场景 else (lambda 日志:日志)
        写会话夹具=写入当前会话夹具(清单,子模式) and ((录制中 and 场景.get('recorded') and 场景.get('hasModelTurn')) or (刷新中 and 比较日志))

        # 录制或刷新时，把夹具和钉住的 sidecar 写回场景目录
        if 写会话夹具:
            断言大于(len(结果['sessionLogs']),0,f'{模式} 没有产出可供采集的会话日志')
            if 刷新中:
                断言相等(len(结果['sessionLogs']),len(夹具文件),f'expected {len(夹具文件)} session logs (parent + children)')
            输出文件=[会话夹具文件名(索引,会话头版本(日志['content'],f'harvested Session {索引}')) for 索引,日志 in enumerate(结果['sessionLogs'])]
            磁盘夹具文本=[]
            for 索引,_名 in enumerate(输出文件):
                旧名=夹具文件[索引] if 索引<len(夹具文件) else None
                路径=os.path.join(目录,旧名) if 旧名 is not None else None
                磁盘夹具文本.append(读取文本(路径) if 路径 is not None and os.path.isfile(路径) else '')
            刷新替换=刷新夹具替换(结果['sessionLogs'],磁盘夹具文本) if 刷新中 else []
            if 刷新中:
                新产夹具文本=[擦除会话快照(可移植夹具(稳定刷新日志(日志['content'],磁盘夹具文本[索引],刷新替换,上下文))) for 索引,日志 in enumerate(结果['sessionLogs'])]
            else:
                新产夹具文本=[擦除会话快照(可移植夹具(日志['content'])) for 日志 in 结果['sessionLogs']]
            输出夹具=脱敏会话快照标识(稳定夹具消息标识(新产夹具文本,磁盘夹具文本))
            for 索引,内容 in enumerate(输出夹具):
                写入文本(os.path.join(目录,输出文件[索引]),内容)
            夹具文件=输出文件#历史世代留在磁盘上，当作不可变的回放输入
            if 场景.get('pinsHeader') is True:
                主日志=结果['sessionLogs'][0]
                提示词列表=归一化系统提示词(主日志['content'],上下文)
                断言相等(len(提示词列表),1+(场景.get('expectedPromptChanges') or 0),f'{模式} 产出的系统提示词条数不等于 1 + expectedPromptChanges')
                提示快照=格式化系统提示词快照(提示词列表[0],提示词列表[1:])
                提示源=提示词源按类.get(类名(场景)) or 场景
                提示路径=os.path.join(快照目录,提示源['name'],系统提示词快照)
                主张共享快照(提示词主张,提示路径,场景['name'],提示快照)
                写入文本(提示路径,提示快照)
                模式集=从头取工具模式(钉住头载荷(主日志['content'],上下文))
                断言相等(len(模式集),1+(场景.get('expectedHeaderChanges') or 0),f'{模式} 产出的工具模式条数不等于 1 + expectedHeaderChanges')
                工具快照=格式化工具模式快照(模式集[0],模式集[1:])
                模式源=模式源按类.get(类名(场景)) or 场景
                模式路径=os.path.join(快照目录,模式源['name'],工具模式快照)
                主张共享快照(模式主张,模式路径,场景['name'],工具快照)
                写入文本(模式路径,工具快照)
            for 索引 in 子模式钉:
                日志=结果['sessionLogs'][索引] if 索引<len(结果['sessionLogs']) else None
                断言真(日志 is not None,f'{模式}：索引 {索引} 没有可用来快照模式的子会话日志')
                模式集=从头取工具模式(钉住头载荷(日志['content'],上下文))
                断言大于(len(模式集),0,f'{模式}：子会话 {索引} 没有产出可快照的工具模式')
                写入文本(os.path.join(目录,子工具模式快照(索引)),格式化工具模式快照(模式集[0],模式集[1:]))
            for 索引 in 子提示钉:
                日志=结果['sessionLogs'][索引] if 索引<len(结果['sessionLogs']) else None
                断言真(日志 is not None,f'{模式}：索引 {索引} 没有可用来快照提示词的子会话日志')
                提示词列表=归一化系统提示词(日志['content'],上下文)
                断言大于(len(提示词列表),0,f'{模式}：子会话 {索引} 没有产出可快照的系统提示词')
                写入文本(os.path.join(目录,子系统提示词快照(索引)),格式化系统提示词快照(提示词列表[0]))

        # 标准输出和会话日志跟已提交的期望逐份比较
        for 期望 in 标准输出期望变体(场景):
            标准出=归一化标准输出(结果['rawStdout'],上下文,{'cwdPathMode':期望['cwdPathMode']})
            期望路径=os.path.join(目录,期望['file'])
            if 刷新中:
                写入文本(期望路径,标准出)
            断言相等(标准出,读取文本(期望路径),f"{期望['file']} mismatch")
        if 比较日志:
            断言相等(len(结果['sessionLogs']),len(夹具文件),'此场景必须为每个会话夹具持久化一份日志')
            收获=[日志['content'] for 日志 in 结果['sessionLogs']]
            夹具内容=[读取文本(os.path.join(目录,名)) for 名 in 夹具文件]
            夹具上下文列表=[夹具上下文(项) for 项 in 夹具内容]
            夹具归一={'sessionIds':[标识 for 项 in 夹具上下文列表 for 标识 in 项['sessionIds']],'cwd':夹具上下文列表[0]['cwd']}
            实际快照=归一化会话快照列表(收获,上下文)
            期望快照=归一化会话快照列表(夹具内容,夹具归一)
            for 索引,实际 in enumerate(实际快照):
                断言相等(实际,期望快照[索引],f'{夹具文件[索引]} mismatch')

        # 每个会话的请求头和提示词都要跟这一类的钉住项一致
        钉场景=钉按类.get(类名(场景)) or 场景
        提示源=提示词源按类.get(类名(场景)) or 钉场景
        模式源=模式源按类.get(类名(场景)) or 钉场景
        钉目录=os.path.join(快照目录,钉场景['name'])
        钉夹具名=列出会话夹具(钉目录)[0]
        钉夹具=读取文本(os.path.join(钉目录,钉夹具名))
        钉住=钉住头载荷(钉夹具,夹具上下文(钉夹具))
        提示快照=读取文本(os.path.join(快照目录,提示源['name'],系统提示词快照))
        初始提示=初始系统提示词快照(提示快照)
        断言相等(len(钉住),1+(钉场景.get('expectedHeaderChanges') or 0),f"钉住夹具（{钉场景['name']}）的 request/header 数量不符合预期")
        断言相等(len(解析系统提示词快照(提示快照)['changes']),钉场景.get('expectedPromptChanges') or 0,f"提示词来源（{提示源['name']}）的系统提示词变更数量不符合预期")
        工具快照=读取文本(os.path.join(快照目录,模式源['name'],工具模式快照))
        工具模式=解析工具模式快照(工具快照)
        钉模式集=[工具模式['initial'],*工具模式['changes']]
        断言相等(len(钉模式集),len(钉住),f"模式来源（{模式源['name']}）的工具模式数量不符合预期")
        钉头列表=[恢复钉住工具模式(头,钉模式集[索引]) for 索引,头 in enumerate(钉住)]
        子钉模式={}
        for 索引 in 子模式钉:
            解析=解析工具模式快照(读取文本(os.path.join(目录,子工具模式快照(索引))))
            子钉模式[索引]=[解析['initial'],*解析['changes']]
        子钉提示={}
        for 索引 in 子提示钉:
            子钉提示[索引]=读取文本(os.path.join(目录,子系统提示词快照(索引)))
        for 日志索引,日志 in enumerate(结果['sessionLogs']):
            子模式项=子钉模式.get(日志索引)
            钉主=场景.get('pinsHeader') is True and 日志索引==0
            期望变更=(场景.get('expectedHeaderChanges') or 0) if 钉主 else 0
            期望提示变更=(场景.get('expectedPromptChanges') or 0) if 钉主 else 0
            断言相等(头变更计数(日志['content']),期望变更,f"session {日志['id']}: changed request/header count")
            头事件=归一化头事件(日志['content'],上下文)
            请求头列表=[事件['header'] for 事件 in 头事件]
            提示词列表=归一化系统提示词(日志['content'],上下文)
            模式集=归一化工具模式(日志['content'],上下文)
            断言相等(len(模式集),len(请求头列表),f"会话 {日志['id']}：每条 request/header 都必须带数组形式的 tools 字段")
            if len(请求头列表)>0:
                断言真(系统提示词先于请求(日志['content']),f"会话 {日志['id']}：第一条 request/header 之前必须有 system/message")
                断言相等(len(提示词列表),1+期望提示变更,f"session {日志['id']}: system/message count")
            if 子模式项 is not None:
                断言相等(len(子模式项),1+头变更计数(日志['content']),f"会话 {日志['id']}：{子工具模式快照(日志索引)} 的工具模式数量不符合预期")
            修订=0
            for 键,头 in enumerate(请求头列表):
                if 头事件[键].get('reason')=='change':
                    修订+=1
                类钉=钉头列表[修订] if 期望变更>0 else 钉头列表[0]
                期望=类钉 if 子模式项 is None else {**类钉,'tools':子模式项[修订]}
                断言相等(头,期望,f"会话 {日志['id']}：第 {键+1} 条 request/header 与钉住的（{钉场景['name']}）头不一致")
            if 期望提示变更==0:
                子提示=子钉提示.get(日志索引)
                源标签=子系统提示词快照(日志索引) if 子提示 is not None else f"{提示源['name']}/{系统提示词快照}"
                for 键,提示 in enumerate(提示词列表):
                    断言相等(格式化系统提示词快照(提示),子提示 if 子提示 is not None else 初始提示,f"session {日志['id']}: system prompt #{键+1} diverged from {源标签}")
            if 钉主:
                钉模式=从头取工具模式(钉住头载荷(日志['content'],上下文))
                断言相等(格式化系统提示词快照(提示词列表[0],提示词列表[1:]),提示快照,f"会话 {日志['id']}：变更后的系统提示词与 {提示源['name']}/{系统提示词快照} 不一致")
                断言相等(格式化工具模式快照(钉模式[0],钉模式[1:]),工具快照,f"会话 {日志['id']}：变更后的工具模式与 {模式源['name']}/{工具模式快照} 不一致")

        # 清单声明了最终工作区才比较目录，否则必须和开场一样
        清单=解析快照清单(读取文本(清单路径),清单路径)
        if (清单.get('workspace') or {}).get('final') is True:
            期望工作区=捕获期望工作区快照(os.path.join(目录,'workspace.expected'))
            断言相等(结果.get('finalWorkspace'),期望工作区,f"{场景['name']}: complete final workspace")
        else:
            断言相等(结果.get('finalWorkspace'),结果.get('initialWorkspace'),f"{场景['name']}：工作区有变化时必须给出 workspace.final")
        return {'skipped':False,'result':结果}

    for 场景 in 场景列表:
        用例.append({'name':f"snapshot: {场景['name']}",'run':(lambda 场景=场景:运行场景用例(场景))})

    def 断言无孤儿():
        '每个场景目录必须已注册'
        磁盘=sorted(名 for 名 in os.listdir(快照目录) if os.path.isdir(os.path.join(快照目录,名)))
        已登记=sorted(场景['name'] for 场景 in 场景列表)
        断言相等(磁盘,已登记,'acp-snapshot：存在多余或缺失的场景目录')
    用例.append({'name':'fixtures:no-orphans','run':断言无孤儿})

    def 断言必需文件():
        '每个已注册场景有其必需 fixture 文件'
        for 场景 in 场景列表:
            名=场景['name']
            目录=os.path.join(快照目录,名)
            文件=[项 for 项 in os.listdir(目录) if os.path.isfile(os.path.join(目录,项))]
            清单路径=os.path.join(目录,'snapshot.yml')
            断言真(os.path.isfile(清单路径),f'{名}/snapshot.yml')
            清单=解析快照清单(读取文本(清单路径),清单路径)
            断言相等(清单.get('profile'),智能体.get('profile') or 'acp',f'{名}: manifest profile')
            断言真('session' not in 清单,f'{名}：ACP 场景拥有自己的会话')
            def 子索引(模式:str)->set:
                '从文件名提取子索引集合'
                结果=set()
                for 项 in 文件:
                    匹配=re.match(模式,项)
                    if 匹配 is not None:
                        结果.add(int(匹配.group(1)))
                return 结果
            断言相等(子索引(r'^tool-schemas\.([1-9]\d*)\.expected\.json$'),set(场景.get('pinsChildToolSchemas') or []),f'{名}：子工具模式伴随文件必须与 pinsChildToolSchemas 一致')
            断言相等(子索引(r'^system-prompt\.([1-9]\d*)\.expected\.md$'),set(场景.get('pinsChildSystemPrompts') or []),f'{名}：子系统提示词伴随文件必须与 pinsChildSystemPrompts 一致')
            断言真(os.path.isfile(os.path.join(目录,'input.json')),f'{名}/input.json')
            断言真(os.path.isfile(os.path.join(目录,'stdout.expected.jsonl')),f'{名}/stdout.expected.jsonl')
            断言相等(os.path.isfile(os.path.join(目录,视窗标准输出快照)),场景.get('pinsNativeWindowsStdout') is True,f'{名}/{视窗标准输出快照} 是否存在必须与 pinsNativeWindowsStdout 一致')
            列出会话夹具(目录)#返回值不用，调用会校验文件名
            断言相等(os.path.isfile(os.path.join(目录,'replay.override.json')),场景.get('overridden') is True,f'{名}/replay.override.json 是否存在必须与 overridden 一致')
            断言相等(os.path.isfile(os.path.join(目录,系统提示词快照)),名 in 提示词所有者,f'{名}/{系统提示词快照} 是否存在必须与快照来源的所有权一致')
            断言相等(os.path.isfile(os.path.join(目录,工具模式快照)),名 in 模式所有者,f'{名}/{工具模式快照} 是否存在必须与快照来源的所有权一致')
            列出会话夹具(目录)#清单校验
    用例.append({'name':'fixtures:required-files','run':断言必需文件})

    def 断言恰一钉():
        '每个头类恰好一个钉场景'
        钉={}
        for 场景 in 场景列表:
            if 场景.get('pinsHeader') is not True:
                continue
            类=类名(场景)
            钉.setdefault(类,[]).append(场景['name'])
        断言相等({类:len(名称列表) for 类,名称列表 in 钉.items()},{类:1 for 类 in 钉按类},'exactly one pin per header class')
        for 场景 in 场景列表:
            断言真(类名(场景) in 钉按类,f'class "{类名(场景)}" (scenario {场景["name"]}) has a pin')
    用例.append({'name':'fixtures:one-pin-per-class','run':断言恰一钉})

    def 断言钉组合():
        '每个钉 fixture 与其引用 sidecar 组合良构'
        for 场景 in 钉按类.values():
            提示来源=提示词源按类.get(类名(场景)) or 场景
            模式来源=模式源按类.get(类名(场景)) or 场景
            夹具文件=列出会话夹具(os.path.join(快照目录,场景['name']))
            夹具=读取文本(os.path.join(快照目录,场景['name'],夹具文件[0]))
            请求头列表=钉住头载荷(夹具,夹具上下文(夹具))
            提示快照内容=读取文本(os.path.join(快照目录,提示来源['name'],系统提示词快照))
            断言相等(len(请求头列表),1+(场景.get('expectedHeaderChanges') or 0),f"{场景['name']}: unexpected request/header count")
            工具快照内容=读取文本(os.path.join(快照目录,模式来源['name'],工具模式快照))
            工具模=解析工具模式快照(工具快照内容)
            模式集=[工具模['initial'],*工具模['changes']]
            断言相等(len(模式集),len(请求头列表),f"{模式来源['name']}: tool-schema sequence must match {场景['name']}'s header sequence")
            for 索引,头 in enumerate(请求头列表):
                恢复钉住工具模式(头,模式集[索引])#必须令牌
            断言大于(len(提示快照内容),0,f"{提示来源['name']}/{系统提示词快照} must not be empty")
            断言真(提示快照内容.endswith('\n'),f"{提示来源['name']}/{系统提示词快照} must end in a newline")
            断言相等(len(解析系统提示词快照(提示快照内容)['changes']),场景.get('expectedPromptChanges') or 0,f"{提示来源['name']}: prompt change count must match {场景['name']}'s expectedPromptChanges")
            断言相等(len(归一化系统提示词(夹具,夹具上下文(夹具))),1+(场景.get('expectedPromptChanges') or 0),f"{场景['name']}: a pinning fixture must carry exactly its declared system/message count")
            断言相等(工具快照内容,格式化工具模式快照(工具模['initial'],工具模['changes']),f"{模式来源['name']}/{工具模式快照} must use canonical JSON formatting")
            断言相等(头变更计数(夹具),场景.get('expectedHeaderChanges') or 0,f"{场景['name']}: a pinning fixture must carry exactly its declared changed headers")
    用例.append({'name':'fixtures:pin-sidecars','run':断言钉组合})

    def 断言唯一共享():
        '每个不同提示词与工具 schema 快照只存一份'
        提示列表=[{'path':f'{所有者}/{系统提示词快照}','content':读取文本(os.path.join(快照目录,所有者,系统提示词快照))} for 所有者 in 提示词所有者]
        模式列表=[{'path':f'{所有者}/{工具模式快照}','content':读取文本(os.path.join(快照目录,所有者,工具模式快照))} for 所有者 in 模式所有者]
        断言唯一快照内容('system-prompt',提示列表)
        断言唯一快照内容('tool-schema',模式列表)
    用例.append({'name':'fixtures:unique-shared','run':断言唯一共享})

    def 断言子伴随():
        '每个声明的子 sidecar 规范且命名真实子项'
        for 场景 in 场景列表:
            目录=os.path.join(快照目录,场景['name'])
            文件=列出会话夹具(目录)
            for 索引 in 场景.get('pinsChildToolSchemas') or []:
                断言真(索引<len(文件),f"{场景['name']}: child schema pin {索引} must name an existing session.<n>.jsonl fixture")
                名=子工具模式快照(索引)
                伴随=读取文本(os.path.join(目录,名))
                解析=解析工具模式快照(伴随)
                断言相等(伴随,格式化工具模式快照(解析['initial'],解析['changes']),f"{场景['name']}/{名} must use canonical JSON formatting")
                断言大于(len(解析['initial']),0,f"{场景['name']}/{名} must pin at least one schema")
            for 索引 in 场景.get('pinsChildSystemPrompts') or []:
                断言真(索引<len(文件),f"{场景['name']}: child prompt pin {索引} must name an existing session.<n>.jsonl fixture")
                名=子系统提示词快照(索引)
                伴随=读取文本(os.path.join(目录,名))
                提示来源=提示词源按类.get(类名(场景)) or 场景
                类钉=读取文本(os.path.join(快照目录,提示来源['name'],系统提示词快照))
                断言子系统提示词快照(伴随,初始系统提示词快照(类钉),f"{场景['name']}/{名}")
    用例.append({'name':'fixtures:child-sidecars','run':断言子伴随})

    def 断言规范存储():
        '每个已提交 JSONL 有合法工具结果与规范存储'
        for 场景 in 场景列表:
            目录=os.path.join(快照目录,场景['name'])
            文件=列出会话夹具(目录)
            for 名 in 文件:
                夹具=读取文本(os.path.join(目录,名))
                断言相等(未知工具调用标识(夹具),[],f"{场景['name']}/{名} contains UNKNOWN_TOOL")
                断言真('/private{{cwd}}' not in 夹具,f"{场景['name']}/{名} carries a non-canonical macOS cwd token")
                断言相等(擦除系统提示词(夹具),夹具,f"{场景['name']}/{名} carries an unscrubbed system prompt")
                断言相等(擦除工具模式(夹具),夹具,f"{场景['name']}/{名} carries unscrubbed tool schemas")
                断言真(系统提示词先于请求(夹具),f"{场景['name']}/{名} has a request/header with no preceding system/message")
            夹具列表=[读取文本(os.path.join(目录,名)) for 名 in 文件]
            断言相等(脱敏会话快照标识(夹具列表),夹具列表,f"{场景['name']}: identity redaction fixed point")
    用例.append({'name':'fixtures:canonical-storage','run':断言规范存储})
    return {'cases':用例,'runAll':lambda:[项['run']() for 项 in 用例]}
