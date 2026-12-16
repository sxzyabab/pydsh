'合并判定按 deny、ask、allow、none 从严到松。钩子输出列表是同一个钩子点上按顺序收集的结果'
合并判定=('allow','ask','deny','none')#合并后的判定

合并结果字段=('decision','reason','stop','stopReason','additionalContext','systemMessages')#合并后的钩子结果字段

def 计算严度(判定):
    '给单条钩子判定打分，供 deny>ask>allow 优先级使用（越高越严）'
    if 判定=='deny' or 判定=='block':#拒绝与阻断最严
        return 3#最严
    if 判定=='ask':#询问次之
        return 2#次严
    if 判定=='approve' or 判定=='allow':#批准与允许最松
        return 1#最松
    return 0#无判定

def 折回合并判定(最高分):
    '把打分折回合并枚举'
    if 最高分==3:#最严为拒绝
        return 'deny'#拒绝
    if 最高分==2:#次严为询问
        return 'ask'#询问
    if 最高分==1:#有允许
        return 'allow'#允许
    return 'none'#无人表态

def 合并钩子输出(钩子输出列表):
    '按优先级把同一钩子点的结果折成一份。空列表给出中性结果'
    #deny 严于 ask 严于 allow；同档原因按钩子顺序收集
    最高=0
    档位原因={}
    停止=False
    停止原因=None
    附加上下文=[]
    系统消息列表=[]
    for 钩子输出 in 钩子输出列表:
        判定=钩子输出['decision'] if 'decision' in 钩子输出 else None
        严度分=计算严度(判定)
        if 严度分>最高:
            最高=严度分
        原因=钩子输出['reason'] if 'reason' in 钩子输出 else None
        if (严度分==3 or 严度分==2) and 原因 is not None and len(原因)>0:
            if 严度分 not in 档位原因:
                档位原因[严度分]=[]
            档位原因[严度分].append(原因)
        if 'continue' in 钩子输出 and 钩子输出['continue'] is False and (not 停止):
            停止=True
            if 'stopReason' in 钩子输出:
                停止原因=钩子输出['stopReason']
        附加=钩子输出['additionalContext'] if 'additionalContext' in 钩子输出 else None
        if 附加 is not None and len(附加)>0:
            附加上下文.append(附加)
        系统=钩子输出['systemMessage'] if 'systemMessage' in 钩子输出 else None
        if 系统 is not None and len(系统)>0:
            系统消息列表.append(系统)
    #胜出档的原因拼进结果；停过才写 stopReason
    胜出原因列表=档位原因[最高] if 最高 in 档位原因 else []
    结果={'decision':折回合并判定(最高),'stop':停止,'additionalContext':附加上下文,'systemMessages':系统消息列表}
    if len(胜出原因列表)>0:
        结果['reason']='\n\n'.join(胜出原因列表)
    if 停止原因 is not None:
        结果['stopReason']=停止原因
    return 结果
