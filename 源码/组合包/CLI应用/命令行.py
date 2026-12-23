'命令行应用的旗标解析：任务位置参数、--session-id、--json 与 --help'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...启动.命令行 import 命令
from ...启动.命令行 import 命令错误
from .进程流 import 内部流
from .json流 import 约束json行

__all__=['命令行','请求了json','准备','读启动载荷','启动载荷']


@数据类(frozen=True)
class 启动载荷:
    '命令行解析出的任务、会话标识与 JSON 旗'
    任务:object
    会话标识:object
    是否json:bool

    def 成字典(自身)->dict:
        '交给运行器配置前按原键组回；缺席字段不写入'
        结果={'json':自身.是否json}
        if 自身.任务 is not None:
            结果['task']=自身.任务
        if 自身.会话标识 is not None:
            结果['sessionId']=自身.会话标识
        return 结果

def 命令行()->命令:
    '本应用的命令：任务位置参数、选项与帮助文本'
    return (命令()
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


def 请求了json(参数列表:list)->bool:
    """原始调用是否点名机器可读流。
    遇 `--` 停止，跳过 `--session-id` 的值
    """
    下标=0
    while 下标<len(参数列表):
        参数=参数列表[下标]
        if 参数=='--':
            return False
        if 参数=='--json':
            return True
        if 参数=='--session-id':
            下标=下标+1
        下标=下标+1
    return False


def 准备(程序:命令,原始参数:list):
    '解析前先换掉报错出口：点名 --json 时错误也走 JSON 行'
    if not 请求了json(原始参数):#普通调用保持默认报错
        return

    def 错误覆盖(消息:str):
        '写出 JSON 错误事件再抛控制流错误'
        正文=消息[7:] if 消息.startswith('error: ') else 消息
        内部流.标准输出.write(约束json行({'type':'error','message':正文})+'\n')
        raise 命令错误(消息,1)

    程序.报告错误=错误覆盖


def 读启动载荷(程序:命令)->启动载荷:
    '从已解析的命令读取任务、会话标识与 JSON 旗'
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
    return 启动载荷(任务,会话标识值,选项['json'] is True if 'json' in 选项 else False)
