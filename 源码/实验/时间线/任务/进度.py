'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from ..记录.记录 import 进度分段

__all__=['度量全部']


def 度量全部(任务表,带分段=False):
    '每片叶子和每个组只量一次。空标识是虚拟根'
    子表={}
    for 任务 in 任务表:
        if 任务['status']=='retired':
            continue
        父=任务['parent']
        if 父 not in 子表:
            子表[父]=[]
        子表[父].append(任务)
    结果={}

    def 访问(标识,模式):
        '自底向上合成这一支的进度'
        #这一支没有子级时停住，调用方改用叶子自己的完成比
        行表=子表.get(标识)
        if 行表 is None:
            return None
        #子级先递归；没有度量的叶子按完成比和剩余时间现算
        值表=[]
        for 任务 in 行表:
            值=访问(任务['id'],任务['mode'])
            if 值 is None:
                进度=1 if 任务['status']=='done' else 任务['done'][0]/任务['done'][1]
                剩余=0 if 任务['status']=='done' else 任务['remaining']
                值={'progress':进度,'remaining':剩余,'status':任务['status']}
            if 带分段 and 'parts' not in 值:
                值['parts']=_空分段()
                值['parts']['done']['fraction']=值['progress']
                其余=_其余状态(值['status'])
                值['parts'][其余]['fraction']=1-值['progress']
                段落=值['status'] if 值['status']=='done' else 其余
                值['parts'][段落]['leaves']=1
                值['parts'][段落]['titles']=[任务['title']]
            结果[任务['id']]=值
            值表.append({'task':任务,'value':值})
        #权重先归一，再按完成、进行、阻塞、暂停的顺序定组状态
        最大=max(任务['timeShare'] for 任务 in 行表)
        合计=0
        for 一对 in 值表:
            合计+=一对['task']['timeShare']/最大
        状态表=[一对['value']['status'] for 一对 in 值表]
        if all(状态=='done' for 状态 in 状态表):
            状态='done'
        elif 'active' in 状态表:
            状态='active'
        elif 'blocked' in 状态表:
            状态='blocked'
        elif 'paused' in 状态表:
            状态='paused'
        else:
            状态='pending'
        #有未知剩余则整组未知；并行取最长一支，串行把各支相加
        时长=[]
        有未知=False
        for 一对 in 值表:
            if 一对['value']['remaining'] is None:
                有未知=True
                时长.append(0)
            else:
                时长.append(一对['value']['remaining'])
        if 状态=='done':
            进度=1
        else:
            加权=0
            for 一对 in 值表:
                份额=一对['task']['timeShare']/最大
                加权+=份额*一对['value']['progress']
            进度=min(0.9999,加权/合计)
        if 有未知:
            剩余=None
        elif 模式=='parallel':
            剩余=max(时长)
        else:
            剩余=sum(时长)
        值={'progress':进度,'remaining':剩余,'status':状态}
        if 带分段:
            值['parts']=_合成分段(值表,最大,合计,值,状态)
        结果[标识]=值
        return 值

    访问(None,'serial')
    return 结果


def _空分段():
    '四种展示状态的空份额'
    结果={}
    for 状态 in 进度分段:
        结果[状态]={'fraction':0,'leaves':0,'titles':[]}
    return 结果


def _其余状态(状态):
    '进行中和阻塞留在自己的段，其余未完成算待开始'
    if 状态=='active' or 状态=='blocked':
        return 状态
    return 'pending'


def _合成分段(值表,最大,合计,值,状态):
    '组的分段按子级权重摊开，完成段跟总进度对齐'
    分段=_空分段()
    for 一对 in 值表:
        子分段=一对['value']['parts']
        权重=(一对['task']['timeShare']/最大)/合计
        for 段名 in 进度分段:
            段=子分段[段名]
            分段[段名]['fraction']+=权重*段['fraction']
            分段[段名]['leaves']+=段['leaves']
            #六条标题够小列表看全，或五条加省略
            还能=6-len(分段[段名]['titles'])
            if 还能>0:
                分段[段名]['titles'].extend(段['titles'][:还能])
    分段['done']['fraction']=值['progress']
    其余=分段['active']['fraction']+分段['pending']['fraction']+分段['blocked']['fraction']
    for 段名 in ('active','pending','blocked'):
        if 其余==0:
            分段[段名]['fraction']=0
        else:
            分段[段名]['fraction']=(分段[段名]['fraction']/其余)*(1-值['progress'])
    if 其余==0:
        分段[_其余状态(状态)]['fraction']=1-值['progress']
    return 分段
