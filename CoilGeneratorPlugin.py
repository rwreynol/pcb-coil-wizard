import pcbnew
import os
import logging
import PCBCoil

class CoilGeneratorPlugin(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = "Multi-Layer Coil Generator"
        self.category = "Coil Tools"
        self.description = "Generates staggered, multi-layer rectangular coils"
        self.show_toolbar_button = True 
        # Optional: path to an icon file
        # self.icon_file_name = os.path.join(os.path.dirname(__file__), 'icon.png')

    def Run(self):
        # Entry point for the plugin
        # Using your staggered logic as the default execution
        self.draw_staggered_coil(
            center_x=100, 
            center_y=100, 
            turns=5, 
            outer_w=150, 
            outer_h=150, 
            trace_w=0.25, 
            spacing=4, 
            chamfer_dist=1,
            clockwise=False
        )

    def draw_staggered_coil(self, center_x, center_y, turns, outer_w, outer_h, trace_w, spacing, chamfer_dist,clockwise=True):
        board = pcbnew.GetBoard()

        width_iu = pcbnew.FromMM(trace_w)
        all_layers = list(board.GetEnabledLayers().CuStack())
        num_layers = len(all_layers)
        layers = all_layers[:num_layers]

        center = (center_x,center_y)
        sep = (spacing,spacing)
        off = (0.5*spacing,0.5*spacing)

        coil = PCBCoil.RectangularCoil()
        outputs = coil.create(center, outer_w, outer_h, chamfer_dist, sep, off, turns, num_layers, clockwise)
        vias = outputs["vias"]
        coils = outputs["traces"]

        for l_idx,layer in enumerate(layers):
            traces = coils[l_idx]
            lx = traces[0]
            ly = traces[1]

            llen = len(lx)

            for i in range(0,llen-1):
                track = pcbnew.PCB_TRACK(board)
                track.SetStart( pcbnew.VECTOR2I(pcbnew.FromMM(lx[i]), 
                                                pcbnew.FromMM(ly[i]) ) )
                track.SetEnd(   pcbnew.VECTOR2I(pcbnew.FromMM(lx[i+1]),   
                                                pcbnew.FromMM(ly[i+1])) )
                track.SetWidth(width_iu)
                track.SetLayer(layer)
                board.Add(track)

        vx = vias[0]
        vy = vias[1]
        for v in range(0,len(vx)):
            via = pcbnew.PCB_VIA(board)
            # Position the via at the end of the last segment
            via_pos = pcbnew.VECTOR2I(pcbnew.FromMM(vx[v]), pcbnew.FromMM(vy[v]))
            via.SetPosition(via_pos)
            via.SetWidth(pcbnew.FromMM(0.6))  # via diameter 0.6 mm
            via.SetDrill(pcbnew.FromMM(0.3))  # drill diameter 0.3 mm
            via.SetLayerPair(layers[0],layers[-1])
            board.Add(via)

        pcbnew.Refresh()

# Register the plugin
CoilGeneratorPlugin().register()