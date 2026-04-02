from matplotlib import pyplot as plt
import math

class PCBCoil(object):

    vias = []
    traces = []

    def __init__(self):
        pass

class RectangularCoil(PCBCoil):

    vias = []
    traces = []

    def __init__(self):
        super().__init__()

    def create(self,c,width,height,chamfer=1,sep=[1.0,1.0],offset=[0.5,0.5],turns=1,layers=2,clockwise=True):
        layer = []

        w2 = float(width)*0.5
        h2 = float(height)*0.5
        
        sep_x = float(sep[0])
        sep_y = float(sep[1])
        n_layers = float(layers)
        x0 = float(c[0])
        y0 = float(c[1])
        ox = abs(float(offset[0]))
        oy = abs(float(offset[1]))

        line_x = []
        line_y = []

        if clockwise:
                flip = 1
        else:
            flip = -1

        # calcualte path
        for i in range(0,turns):
            lx_offset = float(i) * sep_x
            ly_offset = float(i) * sep_y

            line_x.append(lx_offset+chamfer)                #0
            line_x.append(width-chamfer-lx_offset)  #1
            line_x.append(width-lx_offset)          #2
            line_x.append(width-lx_offset)
            line_x.append(width-chamfer-lx_offset)
            line_x.append(lx_offset+chamfer)
            line_x.append(lx_offset)
            line_x.append(lx_offset)                #6
            line_x.append(lx_offset+chamfer)

            line_y.append(ly_offset)                #0
            line_y.append(ly_offset)
            line_y.append(ly_offset+chamfer)
            line_y.append(height-chamfer-ly_offset)
            line_y.append(height-ly_offset)
            line_y.append(height-ly_offset)
            line_y.append(height-chamfer-ly_offset)
            line_y.append(sep_y+chamfer+ly_offset)
            line_y.append(sep_y+ly_offset) 

        line_x.append(0)
        line_y.append(0)

        via_x = []
        via_y = []

        # create all traces for each layer
        for l in range(0,layers):

            via_loc_x =w2+2*sep_x*math.floor(-0.5*(l-n_layers/2))
            lx = line_x# reset lx and ly
            ly = line_y
            
            # reset start and end points
            lx[0]  = via_loc_x#w2+sep_x*((n_layers*0.5-layer_sel)-1)
            lx[-1] = via_loc_x#w2+sep_x*((n_layers*0.5-layer_sel)-1)
            ly[-1] = ly[-2]

            # set even and odd layers
            if ((l+1) % 2) == 1:# odd layer 1 references
                dir_o = 0
                dir_x = 1.0
                via_x.append(lx[-1])
                via_y.append(ly[0]-2*sep_y)
            else:# even layer
                dir_o = 1
                dir_x = -1.0
                via_x.append(lx[-1])
                via_y.append(ly[-1]+2*sep_y)

                #c = 0
                #while c < len(line_x)-1:
                #lx[c+4] += chamfer*0.5
                #ly[c+3] += chamfer*0.5
                #ly[c+2] -= chamfer*0.5
                #lx[c+1] += chamfer*0.5
                #    c += 9

            # normalize to center of coil and add offset
            lx = [ dir_x*(x-w2) + dir_o*ox for x in line_x]
            ly = [       (y-h2) + dir_o*oy for y in line_y]

            # set CCW or CW and add x,y
            for i in range (0,len(lx)):
                lx[i] = flip * lx[i] + x0
                ly[i] += y0

            # append to list
            layer.append( (lx,ly) )

        # normalize via locations to center point
        vias = [ [(x-w2)+x0 for x in via_x],
                 [(y-h2)+y0 for y in via_y] ]

        outputs = {'traces':layer,
                   'vias':vias}

        return outputs


if __name__ == '__main__':
        r = RectangularCoil()

        outputs = r.create((100,100),
                           width=150.0,
                           height=150.0,
                           chamfer=1,
                           sep=(4.0,4.0),
                           offset=(2,2),
                           turns=5,
                           layers=6,
                           clockwise=False)
        
        traces =outputs['traces']
        vias  = outputs['vias']
        print(traces)

        plt.figure()
        c = 0
        ls = ('--','-')
        leg = []
        for l in traces:
            plt.plot(l[0],l[1],ls[(c+1)%2])
            leg.append('Layer %d' % (c+1))
            c += 1
        plt.plot(vias[0],vias[1],'ok')
        plt.axis('equal')
        plt.grid(True)
        plt.legend(leg)
        plt.show()