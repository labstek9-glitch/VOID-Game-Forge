extends Node3D
## Original procedural chunk streaming starter. No external assets required.

const CELLS: int = 16
const SPACING: float = 2.0
const CHUNK_SIZE: float = CELLS * SPACING
const RADIUS: int = 2
const SEED: int = 42
const SPEED: float = 15.0
const GRAVITY: float = 19.0

var chunks: Dictionary = {}
var terrain_material: StandardMaterial3D
var avatar: MeshInstance3D
var camera: Camera3D
var label: Label
var avatar_position := Vector3(0.0, 0.0, 0.0)
var upward_velocity: float = 0.0
var jump_offset: float = 0.0
var camera_yaw: float = 0.0
var last_center := Vector2i(999999, 999999)
var smoke_mode: bool = false


func lattice(x: int, z: int, salt: int) -> float:
	# Explicit, bounded integer arithmetic avoids overflow at practical coordinates.
	const PRIME: int = 65521
	var v: int = posmod(posmod(x, PRIME) * 1031 + posmod(z, PRIME) * 3517 + salt * 97 + SEED, PRIME)
	v = posmod(v * v + 7919 * v + 17, PRIME)
	v = posmod(v * 23143 + 1013, PRIME)
	return 2.0 * float(v) / float(PRIME) - 1.0


func terrain_noise(x: float, z: float, period: float, salt: int) -> float:
	var gx: int = floori(x / period)
	var gz: int = floori(z / period)
	var fx: float = x / period - gx
	var fz: float = z / period - gz
	fx = fx * fx * (3.0 - 2.0 * fx)
	fz = fz * fz * (3.0 - 2.0 * fz)
	return lerpf(lerpf(lattice(gx, gz, salt), lattice(gx + 1, gz, salt), fx), lerpf(lattice(gx, gz + 1, salt), lattice(gx + 1, gz + 1, salt), fx), fz)


func height(x: float, z: float) -> float:
	return 9.0 * terrain_noise(x, z, 80.0, 1) + 3.0 * terrain_noise(x, z, 31.0, 2) + 0.8 * terrain_noise(x, z, 9.0, 3)


func chunk_coords(position: Vector3) -> Vector2i:
	# floor, not truncation: x=-0.01 belongs to chunk -1.
	return Vector2i(floori(position.x / CHUNK_SIZE), floori(position.z / CHUNK_SIZE))


func point(coord: Vector2i, ix: int, iz: int) -> Vector3:
	# Every boundary samples the exact same global position, including negatives.
	var x: float = (coord.x * CELLS + ix) * SPACING
	var z: float = (coord.y * CELLS + iz) * SPACING
	return Vector3(x, height(x, z), z)


func normal_at(x: float, z: float) -> Vector3:
	var dx: float = (height(x + 0.5, z) - height(x - 0.5, z))
	var dz: float = (height(x, z + 0.5) - height(x, z - 0.5))
	return Vector3(-dx, 1.0, -dz).normalized()


func make_chunk(coord: Vector2i) -> MeshInstance3D:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var width: int = CELLS + 1
	for iz in range(width):
		for ix in range(width):
			var p: Vector3 = point(coord, ix, iz)
			var n: Vector3 = normal_at(p.x, p.z)
			vertices.append(p)
			normals.append(n)
			var slope: float = 1.0 - n.y
			var patch: float = terrain_noise(p.x, p.z, 17.0, 4) * 0.5 + 0.5
			var grass: Color = Color("#477d38").lerp(Color("#a6bf64"), patch)
			var rock: Color = Color("#817c6a")
			colors.append(grass.lerp(rock, smoothstep(0.06, 0.27, slope)))
	for iz in range(CELLS):
		for ix in range(CELLS):
			var a: int = iz * width + ix
			var b: int = a + 1
			var c: int = a + width
			var d: int = c + 1
			# Godot front faces use clockwise winding.
			indices.append_array(PackedInt32Array([a, b, c, b, d, c]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, terrain_material)
	var instance := MeshInstance3D.new()
	instance.name = "Chunk_%d_%d" % [coord.x, coord.y]
	instance.mesh = mesh
	add_child(instance)
	return instance


func stream(center: Vector2i) -> void:
	if center == last_center:
		return
	var required: Dictionary = {}
	for z in range(center.y - RADIUS, center.y + RADIUS + 1):
		for x in range(center.x - RADIUS, center.x + RADIUS + 1):
			var coord := Vector2i(x, z)
			required[coord] = true
			if not chunks.has(coord):
				chunks[coord] = make_chunk(coord)
	for old in chunks.keys():
		if not required.has(old):
			var node: MeshInstance3D = chunks[old]
			# Detach immediately so replacement happens within this tick.
			remove_child(node)
			node.queue_free()
			chunks.erase(old)
	last_center = center


func setup_scene() -> void:
	terrain_material = StandardMaterial3D.new()
	terrain_material.vertex_color_use_as_albedo = true
	terrain_material.roughness = 0.9
	# Procedural atmospheric sky and sun. Compatibility renderer is intentional.
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("#4d8dbf")
	sky_material.sky_horizon_color = Color("#dce2ce")
	sky_material.ground_bottom_color = Color("#5b6855")
	var sky := Sky.new()
	sky.sky_material = sky_material
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.85
	var world_environment := WorldEnvironment.new()
	world_environment.environment = env
	add_child(world_environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40.0, -34.0, 0.0)
	sun.light_color = Color("#fff2dc")
	sun.light_energy = 1.2
	sun.shadow_enabled = true
	add_child(sun)
	avatar = MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.5
	capsule.height = 1.8
	avatar.mesh = capsule
	var player_mat := StandardMaterial3D.new()
	player_mat.albedo_color = Color("#d27638")
	avatar.material_override = player_mat
	add_child(avatar)
	camera = Camera3D.new()
	camera.current = true
	camera.far = 120.0
	camera.fov = 75.0
	add_child(camera)
	var hud := CanvasLayer.new()
	label = Label.new()
	label.position = Vector2(18, 14)
	label.add_theme_color_override("font_color", Color.WHITE)
	label.add_theme_color_override("font_shadow_color", Color.BLACK)
	label.add_theme_constant_override("shadow_offset_x", 2)
	label.add_theme_constant_override("shadow_offset_y", 2)
	hud.add_child(label)
	add_child(hud)


func _ready() -> void:
	smoke_mode = "--smoke" in OS.get_cmdline_user_args()
	setup_scene()
	stream(chunk_coords(avatar_position))
	update_visuals()
	if smoke_mode:
		call_deferred("smoke_test")


func _physics_process(delta: float) -> void:
	if smoke_mode:
		return
	var movement := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	movement = movement.limit_length(1.0).rotated(-camera_yaw)
	avatar_position.x += movement.x * SPEED * delta
	avatar_position.z += movement.y * SPEED * delta
	if Input.is_physical_key_pressed(KEY_Q):
		camera_yaw += delta * 1.8
	if Input.is_physical_key_pressed(KEY_E):
		camera_yaw -= delta * 1.8
	if jump_offset <= 0.0 and Input.is_physical_key_pressed(KEY_SPACE):
		upward_velocity = 7.0
	upward_velocity -= GRAVITY * delta
	jump_offset = maxf(0.0, jump_offset + upward_velocity * delta)
	if jump_offset == 0.0:
		upward_velocity = 0.0
	if Input.is_physical_key_pressed(KEY_ESCAPE):
		get_tree().quit()
	stream(chunk_coords(avatar_position))
	update_visuals()


func update_visuals() -> void:
	avatar_position.y = height(avatar_position.x, avatar_position.z) + jump_offset + 0.9
	avatar.position = avatar_position
	var offset := Vector3(0.0, 7.0, 12.0).rotated(Vector3.UP, camera_yaw)
	camera.position = avatar_position + offset
	camera.look_at(avatar_position + Vector3(0.0, 0.9, 0.0), Vector3.UP)
	label.text = "VOID GAME FORGE  |  W A S D move   Q / E orbit   Space jump\nChunk %s  |  %d active  |  Height %.2f m" % [str(last_center), chunks.size(), avatar_position.y]


func verify(condition: bool, note: String) -> bool:
	if not condition:
		push_error("SMOKE FAIL: " + note)
	return condition


func smoke_test() -> void:
	var ok: bool = true
	ok = verify(chunk_coords(Vector3(-0.01, 0.0, -CHUNK_SIZE)) == Vector2i(-1, -1), "negative coordinates") and ok
	ok = verify(chunk_coords(Vector3(-CHUNK_SIZE - 0.01, 0.0, CHUNK_SIZE)) == Vector2i(-2, 1), "negative boundary") and ok
	var seam_points: int = 0
	for center in [Vector2i.ZERO, Vector2i(-7, -3), Vector2i(101, -99)]:
		for j in range(CELLS + 1):
			var west: Vector3 = point(center, 0, j)
			var east: Vector3 = point(center, CELLS, j)
			var north: Vector3 = point(center, j, 0)
			var south: Vector3 = point(center, j, CELLS)
			ok = verify(west == point(center + Vector2i(-1, 0), CELLS, j), "west seam") and ok
			ok = verify(east == point(center + Vector2i(1, 0), 0, j), "east seam") and ok
			ok = verify(north == point(center + Vector2i(0, -1), j, CELLS), "north seam") and ok
			ok = verify(south == point(center + Vector2i(0, 1), j, 0), "south seam") and ok
			seam_points += 4
	var count: int = (2 * RADIUS + 1) * (2 * RADIUS + 1)
	ok = verify(chunks.size() == count, "initial chunk bound") and ok
	var center_mesh: MeshInstance3D = chunks[Vector2i.ZERO]
	ok = verify(center_mesh.mesh.surface_get_array_len(0) == (CELLS + 1) * (CELLS + 1), "vertex count") and ok
	ok = verify(center_mesh.mesh.surface_get_array_index_len(0) == 6 * CELLS * CELLS, "index count") and ok
	# Compare the data Godot actually admitted to ArrayMesh, not only height calls.
	var center_arrays: Array = center_mesh.mesh.surface_get_arrays(0)
	var east_mesh: MeshInstance3D = chunks[Vector2i(1, 0)]
	var east_arrays: Array = east_mesh.mesh.surface_get_arrays(0)
	var south_mesh: MeshInstance3D = chunks[Vector2i(0, 1)]
	var south_arrays: Array = south_mesh.mesh.surface_get_arrays(0)
	var grid_width: int = CELLS + 1
	var mesh_seams: int = 0
	for j in range(grid_width):
		for channel in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_COLOR]:
			ok = verify(center_arrays[channel][j*grid_width+CELLS] == east_arrays[channel][j*grid_width], "east resident mesh seam") and ok
			ok = verify(center_arrays[channel][CELLS*grid_width+j] == south_arrays[channel][j], "south resident mesh seam") and ok
			mesh_seams += 2
	var old_id: int = center_mesh.get_instance_id()
	stream(Vector2i(-11, 9))
	ok = verify(chunks.size() == count and not chunks.has(Vector2i.ZERO), "eviction after move") and ok
	await get_tree().process_frame
	ok = verify(not is_instance_id_valid(old_id), "evicted node freed") and ok
	stream(Vector2i.ZERO)
	ok = verify(chunks.size() == count and chunks.has(Vector2i.ZERO), "return rebuild") and ok
	print("VOID Godot smoke: %s; seam points=%d; mesh seam values=%d; active chunks=%d; vertices/chunk=%d; triangles/chunk=%d" % ["PASS" if ok else "FAIL", seam_points, mesh_seams, chunks.size(), (CELLS+1)*(CELLS+1), 2*CELLS*CELLS])
	get_tree().quit(0 if ok else 1)
