import bpy

bl_info = {
    "name": "Bake Image Setup",
    "author": "Gemini",
    "version": (1, 0),
    "blender": (3, 0, 0),
    "location": "3D Viewport > Sidebar > Bake Setup",
    "description": "Sets up image texture nodes for baking across multiple materials.",
    "warning": "",
    "doc_url": "",
    "category": "Material",
}

class BakeImageSetupProperties(bpy.types.PropertyGroup):
    """Properties for the Bake Image Setup Add-on."""
    image_name: bpy.props.StringProperty(
        name="Image Name",
        description="Name for the new bake image (e.g., 'Baked_Diffuse')",
        default="Baked_Texture"
    )
    image_width: bpy.props.IntProperty(
        name="Width",
        description="Width of the bake image in pixels",
        default=2048,
        min=1,
        max=8192
    )
    image_height: bpy.props.IntProperty(
        name="Height",
        description="Height of the bake image in pixels",
        default=2048,
        min=1,
        max=8192
    )

class BakeImageSetupOperator(bpy.types.Operator):
    """Operator to setup image texture nodes for baking."""
    bl_idname = "object.bake_image_setup"
    bl_label = "Setup Bake Images"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        """Main execution logic for the operator."""
        props = context.scene.bake_image_setup_props
        image_name = props.image_name
        image_width = props.image_width
        image_height = props.image_height

        selected_objects = context.selected_objects
        if not selected_objects:
            self.report({'WARNING'}, "No objects selected. Please select objects to set up for baking.")
            return {'CANCELLED'}

        # Keep track of materials processed to avoid redundant image creation/selection
        processed_materials = set()
        
        # Ensure only mesh objects are processed
        mesh_objects = [obj for obj in selected_objects if obj.type == 'MESH']

        if not mesh_objects:
            self.report({'WARNING'}, "No mesh objects selected. Please select at least one mesh object.")
            return {'CANCELLED'}

        for obj in mesh_objects:
            # Ensure the object is active for context-sensitive operations (like node selection)
            context.view_layer.objects.active = obj
            
            if not obj.data.materials:
                self.report({'INFO'}, f"Object '{obj.name}' has no materials. Skipping.")
                continue

            # Corrected: obj.data.materials directly provides the Material objects
            for material in obj.data.materials: 
                if not material:
                    continue

                # Skip if this material has already been processed for this run
                if material.name in processed_materials:
                    continue
                
                # Add material to processed set
                processed_materials.add(material.name)

                # Ensure material uses nodes
                if not material.use_nodes:
                    material.use_nodes = True

                nodes = material.node_tree.nodes
                
                # Check if the image already exists in Blender's data
                if image_name not in bpy.data.images:
                    # Create a new image if it doesn't exist
                    new_image = bpy.data.images.new(
                        name=image_name,
                        width=image_width,
                        height=image_height,
                        alpha=True, # Often useful for baked textures
                        float_buffer=False # Usually fine for most bake types
                    )
                    # Fill with black and alpha 0 (transparent)
                    pixels = [0.0] * (image_width * image_height * 4)
                    new_image.pixels = pixels
                    self.report({'INFO'}, f"Created new image: {image_name} ({image_width}x{image_height})")
                else:
                    new_image = bpy.data.images[image_name]
                    # Optional: Resize existing image if dimensions don't match
                    if new_image.size[0] != image_width or new_image.size[1] != image_height:
                        self.report({'INFO'}, f"Resizing existing image '{image_name}' to {image_width}x{image_height}.")
                        new_image.scale(image_width, image_height)
                    # Clear existing image content for a fresh bake
                    pixels = [0.0] * (image_width * image_height * 4)
                    new_image.pixels = pixels
                    self.report({'INFO'}, f"Using existing image: {image_name}")

                # Find or create an Image Texture node for the bake image
                bake_image_node = None
                for node in nodes:
                    if node.type == 'TEX_IMAGE' and node.image == new_image:
                        bake_image_node = node
                        break
                
                if not bake_image_node:
                    bake_image_node = nodes.new(type='ShaderNodeTexImage')
                    bake_image_node.image = new_image
                    # Position the node for better readability (optional)
                    bake_image_node.location = (-300, 300) # Arbitrary position

                # Crucial step for baking: Select the image texture node
                # Deselect all nodes first to ensure only the target is selected
                for node in nodes:
                    node.select = False
                bake_image_node.select = True
                nodes.active = bake_image_node # Set as active node

                self.report({'INFO'}, f"Set up material '{material.name}' with image '{image_name}'.")

        self.report({'INFO'}, "Bake image setup complete for selected objects.")
        return {'FINISHED'}

class BakeImageSetupPanel(bpy.types.Panel):
    """Creates a Panel in the 3D Viewport Sidebar."""
    bl_label = "Bake Image Setup"
    bl_idname = "VIEW3D_PT_BakeImageSetup"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Bake Setup' # Name of the tab in the N-panel

    def draw(self, context):
        """Draws the UI elements in the panel."""
        layout = self.layout
        props = context.scene.bake_image_setup_props

        row = layout.row()
        row.label(text="Bake Image Settings:")

        layout.prop(props, "image_name")
        layout.prop(props, "image_width")
        layout.prop(props, "image_height")

        layout.operator(BakeImageSetupOperator.bl_idname, text="Setup Bake Images", icon='TEXTURE')

        # Optional: Add a reminder for the user
        layout.separator()
        box = layout.box()
        box.label(text="Important for Baking:")
        box.label(text="- Ensure Cycles is selected as render engine.")
        box.label(text="- Go to Render Properties > Bake.")
        box.label(text="- Select Bake Type (e.g., Diffuse, Normal).")
        box.label(text="- Click 'Bake' button.")
        box.label(text="- Save the baked image after each bake!")


# Registration
classes = (
    BakeImageSetupProperties,
    BakeImageSetupOperator,
    BakeImageSetupPanel,
)

def register():
    """Registers all classes when the add-on is enabled."""
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.bake_image_setup_props = bpy.props.PointerProperty(type=BakeImageSetupProperties)

def unregister():
    """Unregisters all classes when the add-on is disabled."""
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.bake_image_setup_props

if __name__ == "__main__":
    register()
