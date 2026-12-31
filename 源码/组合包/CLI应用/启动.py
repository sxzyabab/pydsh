'启动命令行应用：解析任务调用，建基础树，挂一次性运行器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ..嵌入式 import 根上下文工具
lazy from ..嵌入式 import 条目装配工具
lazy from . import 运行器 as 运行器插件
lazy from .命令行 import 启动载荷
lazy from ...启动.命令行 import 命令,命令错误
lazy from .进程流 import 内部流
lazy from .json流 import 约束json工具

__all__=['启动命令行']


def 启动命令行(令牌:list,收集:可调用|None=None):
    '解析任务调用，建树，运行器接管输出与退出'
    #与配置档共用同一份旗标表
    程序=(命令()
        .设置程序名('dsh --profile headless')
        .设置描述('回答一项任务后退出；答案走标准输出，诊断走标准错误。')
        .设置帮助选项('-h, --help','显示此帮助')
        .添加选项('--json','向标准输出写换行分隔的运行事件，而不是终局消息')
        .添加选项('--session-id <id>','收养具有此 id 的已持久化会话；未知 id 视为错误')
        .添加位置参数('[task...]','任务文本；多个词用空格拼接，`-` 表示从标准输入读取')
        .追加帮助文本('after','''
示例:
  dsh --profile headless "run the tests"          回答一项任务后退出
  echo "run the tests" | dsh --profile headless   从标准输入读任务
  dsh --profile headless --json "run the tests"   发出机器可读运行事件
  dsh --profile headless --session-id session-… "continue"   恢复已有会话
''')
    )
    下标=0
    请求json=False
    while 下标<len(令牌):
        参数=令牌[下标]
        if 参数=='--':
            请求json=False
            break
        if 参数=='--json':
            请求json=True
            break
        if 参数=='--session-id':
            下标=下标+1
        下标=下标+1
    if 请求json:#普通调用保持默认报错
        def 错误覆盖(消息:str):
            '写出 JSON 错误事件再抛控制流错误'
            正文=消息[7:] if 消息.startswith('error: ') else 消息
            内部流.标准输出.write(约束json工具.约束json行({'type':'error','message':正文})+'\n')
            raise 命令错误(消息,1)
        程序.报告错误=错误覆盖
    程序.解析参数(令牌)
    #`-` 必须单独出现，拼出来的空白任务也拒绝
    位置词=程序.位置词
    if len(位置词)>1 and '-' in 位置词:
        程序.报告错误('error: `-` 必须是唯一的任务参数')
    拼接=' '.join(位置词)
    if len(位置词)>0 and 拼接.strip()=='':
        程序.报告错误('error: 必须提供任务，例如：dsh --profile headless "run the tests"')
    任务=None if len(位置词)==0 else 拼接
    #没给任务时，只有非终端的标准输入才能从管道读
    if 任务 is None and 内部流.标准输入是否终端():
        程序.报告错误('error: 必须提供任务，例如：dsh --profile headless "run the tests"')
    #空的 --session-id 拒绝；json 只认显式真
    选项=程序.读取选项()
    会话标识值=选项['sessionId'] if 'sessionId' in 选项 else None
    if 会话标识值 is not None and 会话标识值.strip()=='':
        程序.报告错误('error: --session-id 需要非空会话 id')
    载荷=启动载荷(任务,会话标识值,选项['json'] is True if 'json' in 选项 else False)
    主目录=主目录路径工具.解析主目录()
    上下文=根上下文工具.建根上下文(主目录)
    def 退出进程(码:int):
        '以该退出码结束进程'
        raise SystemExit(码)
    上下文.提供服务('appExit',退出进程)#运行器只请求退出，不直接结束进程
    配置=载荷.成字典()#运行器配置，缺席字段保持未给
    #基础行后面追加一次性运行器，再装上这棵树
    from ..嵌入式 import 基础条目工具
    排除={'credentials','deepseek-account'}#一次性调用用启动时凭据
    条目=[项 for 项 in 基础条目工具.基础条目(主目录,os.getcwd()) if 项[0] not in 排除]
    条目.append(('headless-runner',运行器插件,配置))
    条目装配工具.装上条目(上下文,条目,'命令行插件',{'agent-loop','headless-runner'},收集)
