'把还活着的对象写成 JSON。循环的位置存储标成循环，格式失败不拆掉视图'
from __future__ import annotations
import json

class 检查器json书写器:
    '只把祖先算作循环。兄弟之间的再次引用仍写出完整值'
    def __init__(自身):
        '祖先栈和 Map、Set 转出来的容器'
        自身.祖先=[]
        自身.容器={}#原对象身份到已经转过的容器

    def 写入(自身,原值:object)->str:
        '按两格缩进写出。不能序列化时返回空文本'
        try:
            结果=自身.转换(None,原值)
            文本=json.dumps(结果,ensure_ascii=False,indent=2)
        except (TypeError,ValueError):
            return ''#与 stringify 得不到字符串时一样
        if not isinstance(文本,str):
            return ''
        return 文本

    def 转换(自身,父对象:object,原值:object)->object:
        '按父对象退栈，再决定是原值、容器还是循环标记'
        #JSON 标量原样；其余非容器收成文本，避免整段失败
        if isinstance(原值,bool) or 原值 is None or isinstance(原值,(int,float,str)):
            return 原值
        if not isinstance(原值,(dict,list,set,tuple)):
            return str(原值)
        #回到当前父对象，弹出已经走完的兄弟
        while len(自身.祖先)>0 and 自身.祖先[-1] is not 父对象:
            自身.祖先.pop()
        呈现=原值
        标识=id(原值)
        #集合只转一次数组，后面用这份判断循环
        if isinstance(原值,set):
            已有=自身.容器.get(标识)
            if 已有 is None:
                已有=list(原值)
                自身.容器[标识]=已有
            呈现=已有
        if any(祖先项 is 呈现 for 祖先项 in 自身.祖先):
            return '[Circular]'
        自身.祖先.append(呈现)
        if isinstance(呈现,dict):
            #新对象，避免边走边改原数据；子值的父是这个对象
            输出={}
            for 字段名,内容 in 呈现.items():
                输出[str(字段名)]=自身.转换(呈现,内容)
            return 输出
        输出=[]
        for 内容 in 呈现:
            输出.append(自身.转换(呈现,内容))
        return 输出

def 检查器json(原值:object)->dict:
    '序列化原始详情。失败时把错误文本交给详情面板，不让视图退场'
    try:
        return {'text':检查器json书写器().写入(原值),'failed':False}
    except Exception as 错误:
        return {'text':str(错误),'failed':True}
