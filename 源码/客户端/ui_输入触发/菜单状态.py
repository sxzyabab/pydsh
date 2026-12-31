'菜单名册的形状、归约和页眉。控制器靠混入块拿走这一组方法'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['是空白','收成关闭','首个高亮','仍有效高亮','各组就绪且空','菜单状态']

@数据类(frozen=True)
class 高亮点:
    '菜单高亮指向的源和下标'
    高亮源:object
    下标:int

def 是空白(字符:str)->bool:
    'Unicode 空白，含换行'
    return 字符.isspace()

def 收成关闭(状态:dict)->dict:
    '关上菜单，世代留着，好让还在飞的结算可以丢掉'
    if 状态['open'] or 状态['hit'] is not None or len(状态['groups'])>0 or 状态['highlight'] is not None:
        return {'open':False,'hit':None,'generation':状态['generation'],'groups':[],'highlight':None}
    return 状态#本来就是关的，留同一份

def 首个高亮(组列表:list)->高亮点|None:
    '第一个非空就绪组的第一项，否则 None'
    for 组 in 组列表:
        if 组['status']=='ready' and len(组['items'])>0:
            return 高亮点(高亮源=组['source'],下标=0)
    return None

def 仍有效高亮(高亮:高亮点|None,组列表:list)->高亮点|None:
    '高亮仍指向就绪项时原样返回，否则 None'
    if 高亮 is None:
        return None
    组=None
    for 项 in 组列表:
        if 项['source']==高亮.高亮源:
            组=项
            break
    if 组 is not None and 组['status']=='ready' and 高亮.下标<len(组['items']):
        return 高亮
    return None

def 各组就绪且空(组列表:list)->bool:
    '每一组都就绪且没有候选项。空名册也算'
    for 组 in 组列表:
        if 组['status']!='ready' or len(组['items'])!=0:
            return False
    return True

class 菜单状态:
    '菜单归约、页眉和驳回记录的混入块。不带状态'
    def hover(自身,源名:str,下标:int):
        '把共享高亮停在指针下的这一行'
        if 自身.已拆除:
            return
        自身.归约({'type':'hover','source':源名,'index':下标})

    def 投影(自身)->dict:
        '交给源的会话身份。这一场作用域里不变'
        return {'sessionId':自身.依赖['sessionId']}

    def 刷新页眉(自身,命中:dict,名册:list):
        '重新问名册里有页眉的源，再发布面包屑'
        投影=自身.投影()
        屑表={}
        for 源 in 名册:
            取页眉=源.页眉
            if 取页眉 is None:
                continue
            try:#页眉失败不能把菜单打掉
                发布=取页眉(投影,{'query':命中['query'],'quoted':命中['quoted'],'drilled':自身.已钻})
            except Exception as 错误:
                自身.依赖['actx'].日志.错误('[ui-input-trigger] source "'+str(源.源名)+'" header failed:',错误)
                continue
            if 发布 is None or len(发布)==0:
                continue
            屑表[源.源名]=发布
        自身.写页眉(屑表)

    def 写页眉(自身,下一:dict):
        '两份都空就不要换引用'
        if len(自身.页眉)==0 and len(下一)==0:
            return
        自身.设页眉(下一)

    def 记下驳回(自身):
        '记下当前这个词。光标回到原处也不能把菜单再打开'
        命中=自身.命中
        if 命中 is None:
            自身.已驳回=None
            return
        自身.已驳回={
            'trigger':命中['trigger'],
            'query':命中['query'],
            'quoted':命中['quoted'],
            'start':命中['span']['start'],
            'end':命中['span']['end'],
        }

    def 清启动器(自身):
        '有启动器标记就清掉'
        if 自身.启动器源 is not None:
            自身.设启动器(None)

    def 归约(自身,事件:dict):
        '把菜单事件归约后写回。关上时清掉启动器、下钻和页眉'
        当前=自身.菜单
        种类=事件['type']
        下一=当前#空操作留同一份
        #新查询把各组改成等待，行和高亮先留着
        if 种类=='hit':
            if 事件['hit'] is None:
                下一=收成关闭(当前)
            else:
                新组=[]
                for 组 in 当前['groups']:
                    拷贝=dict(组)
                    拷贝['status']='pending'
                    新组.append(拷贝)
                下一={
                    'open':True,
                    'hit':事件['hit'],
                    'generation':当前['generation']+1,
                    'groups':新组,
                    'highlight':当前['highlight'],
                }
        #这一代的源到齐且没有任何行时，菜单自己关上
        elif 种类=='source-settled':
            if 当前['open'] is True and 事件['generation']==当前['generation']:
                下标=-1
                序=0
                while 序<len(当前['groups']):
                    if 当前['groups'][序]['source']==事件['source']:
                        下标=序
                        break
                    序+=1
                if 下标>=0:
                    项=事件['items'] if 'items' in 事件 and 事件['items'] is not None else []
                    新组=[]
                    序=0
                    while 序<len(当前['groups']):
                        组=当前['groups'][序]
                        if 序==下标:
                            拷贝=dict(组)
                            拷贝['status']='ready'
                            拷贝['items']=项
                            新组.append(拷贝)
                        else:
                            新组.append(组)
                        序+=1
                    if 各组就绪且空(新组):
                        下一=收成关闭(当前)
                    else:
                        高亮=仍有效高亮(当前['highlight'],新组)
                        if 高亮 is None:
                            高亮=首个高亮(新组)
                        下一=dict(当前)
                        下一['groups']=新组
                        下一['highlight']=高亮
        #源失败就静默摘掉，不把整张菜单打掉
        elif 种类=='source-failed':
            if 当前['open'] is True and 事件['generation']==当前['generation']:
                有=False
                for 组 in 当前['groups']:
                    if 组['source']==事件['source']:
                        有=True
                        break
                if 有:
                    新组=[]
                    for 组 in 当前['groups']:
                        if 组['source']!=事件['source']:
                            新组.append(组)
                    if len(新组)==0 or 各组就绪且空(新组):
                        下一=收成关闭(当前)
                    else:
                        高亮=仍有效高亮(当前['highlight'],新组)
                        if 高亮 is None:
                            高亮=首个高亮(新组)
                        下一=dict(当前)
                        下一['groups']=新组
                        下一['highlight']=高亮
        #高亮在就绪行之间循环；向下从第一行，向上从最后一行
        elif 种类=='move':
            if 当前['open'] is True:
                位置列=[]
                for 组 in 当前['groups']:
                    if 组['status']!='ready':
                        continue
                    序=0
                    while 序<len(组['items']):
                        位置列.append(高亮点(高亮源=组['source'],下标=序))
                        序+=1
                if len(位置列)>0:
                    高亮=当前['highlight']
                    所在=-1
                    if 高亮 is not None:
                        序=0
                        while 序<len(位置列):
                            点=位置列[序]
                            if 点.高亮源==高亮.高亮源 and 点.下标==高亮.下标:
                                所在=序
                                break
                            序+=1
                    if 所在<0:
                        下一序=0 if 事件['dir']==1 else len(位置列)-1
                    else:
                        下一序=(所在+事件['dir']+len(位置列))%len(位置列)
                    下一高亮=位置列[下一序]
                    if 高亮 is None or 下一高亮.高亮源!=高亮.高亮源 or 下一高亮.下标!=高亮.下标:
                        下一=dict(当前)
                        下一['highlight']=下一高亮
        elif 种类=='hover':
            if 当前['open'] is True:
                目标=仍有效高亮(高亮点(高亮源=事件['source'],下标=事件['index']),当前['groups'])
                if 目标 is not None:
                    高亮=当前['highlight']
                    if 高亮 is None or 高亮.高亮源!=目标.高亮源 or 高亮.下标!=目标.下标:
                        下一=dict(当前)
                        下一['highlight']=目标
        elif 种类=='close':
            下一=收成关闭(当前)
        if 下一 is not 当前:
            自身.设菜单(下一)
        if 下一['open'] is True:
            return#启动器、下钻和页眉都留着
        自身.清启动器()
        自身.已钻=False
        自身.写页眉({})
