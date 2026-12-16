'标准错误摘要是写入 hook/result 的 stderr 截断文本。线协议键仍是 stderrSummary、stderrSummaryMaxChars'
默认标准错误摘要最大字节=500#按 UTF-8 字节计，不是字符数
钩子调用=dict
钩子结果记录=dict

def 按utf8字节截断(文本,最大字节):
    '按 UTF-8 字节截断，切点落在字符边界'
    数据=文本.encode('utf-8')
    if len(数据)<=最大字节:
        return 文本
    切点=最大字节
    while 切点>0 and (数据[切点]&0xC0)==0x80:#0x80 是 UTF-8 续字节
        切点-=1
    return 数据[0:切点].decode('utf-8')

def 摘要标准错误(标准错误,最大字节):
    '为 stderrSummary 按 UTF-8 字节截断钩子 stderr：先去空白，空则 None，超过上限则切开并加省略号'
    修剪=(标准错误 if 标准错误 is not None else '').strip()
    if len(修剪)==0:
        return None
    编码=修剪.encode('utf-8')
    if len(编码)>最大字节:
        return 按utf8字节截断(修剪,最大字节)+'…'
    return 修剪

def 追加钩子调用(会话,调用):
    '向会话追加一条 hook/invoked 事件，写明处理器和钩子点。缺省的 matcher 不写入载荷。调用是 dict，会话是对象'
    载荷={
        'turn':调用['turn'],
        'point':调用['point'],
        'dialect':调用['dialect'],
        'handlerId':调用['handlerId'],
    }
    if 'matcher' in 调用:
        载荷['matcher']=调用['matcher']
    会话.追加('hook/invoked',载荷)

def 追加钩子结果(会话,记录):
    '追加与 hook/invoked 成对的持久结果。记下的决策依次是已解析决策，再是 continue:false 时的 stop，否则 pass。记录与输出都是 dict'
    输出=记录['output']
    标准错误=输出['stderr'] if 'stderr' in 输出 else ''
    摘要=摘要标准错误(标准错误,记录['stderrSummaryMaxChars'])
    if 'decision' in 输出:
        判定=输出['decision']
    elif 'continue' in 输出 and 输出['continue'] is False:
        判定='stop'
    else:
        判定='pass'
    载荷={
        'turn':记录['turn'],
        'point':记录['point'],
        'handlerId':记录['handlerId'],
        'decision':判定,
        'durationMs':记录['durationMs'],
    }
    if 'exitCode' in 输出 and 输出['exitCode'] is not None:#0 是合法退出码
        载荷['exitCode']=输出['exitCode']
    if 摘要 is not None:
        载荷['stderrSummary']=摘要
    会话.追加('hook/result',载荷)
