import partspy


def monotonic():
    return partspy.ticks()/1000


def sleep(seconds):
    partspy.wait(int(seconds*1000))
