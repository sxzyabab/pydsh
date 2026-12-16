'触发源面对的类型。运行时只有别名，字段名保持上游原文'
__all__=[
    '客户端会话上下文','触发字符','触发位置','选定途径','选定动作','候选图标',
    '输入触发候选','输入触发屑','页眉请求','提交信封','提交附件',
    '候选请求','输入触发选定','引用编解码','输入触发源','触发守卫',
    '词跨度','命令认领','引用插入','提交结果','选定结果',
    '仲裁键','仲裁结果','开始命令请求','插入引用请求','消费词请求','插入文本请求',
]

#字段 sessionId
客户端会话上下文=dict
触发字符=('/','@')
触发位置=('leading','inline')
选定途径=('menu','space','enter')
选定动作=('pick','drill')
候选图标=('file','folder','session')
#字段 name / label / description / icon / hint / section / value / drill
输入触发候选=dict
#字段 label / value / current
输入触发屑=dict
#字段 query / quoted / drilled
页眉请求=dict
#字段 attachments
提交信封=dict
提交附件=dict
#字段 query / quoted / position / drilled / signal
候选请求=dict
#字段 candidate / session / position / via / action / span
输入触发选定=dict
#方法 clipboardText(ref) / serialize(ref, signal)
引用编解码=dict#登记边界收成引用编解码记录
#字段 trigger / name / order / showGroupTitle / codec
#方法 candidates / header / onPick / matchSpace / matchEnter / matchClaim / warm / lexicon / subscribeLexicon / openReference
输入触发源=dict#登记边界收成触发源记录
#字段 tier：plain / claimed / frozen
触发守卫=dict
#字段 start / end / draftRev
词跨度=dict
#字段 token / hint / submit
命令认领=dict
#字段 source / ref / label / appearance / clipboardText
引用插入=dict
#字段 kind / text
提交结果=dict
选定结果=object#claim、insert、text、handled 或 None
仲裁键=('up','down','escape','tabBack','enter','tab')
仲裁结果=('pass','consumed','pick-highlighted')#交给浏览器、菜单吃掉，或落定高亮
#字段 claim / span
开始命令请求=dict#slash/input-begin-command
#字段 reference / span
插入引用请求=dict#slash/input-insert-reference
#字段 guard
消费词请求=dict#slash/input-consume-token
#字段 text / span / continue
插入文本请求=dict#slash/input-insert-text
