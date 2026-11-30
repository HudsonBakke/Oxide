// Verify that the public C ABI is usable and links with C++ name mangling enabled.
#include "../include/oxide.h"
#include <type_traits>

static_assert(std::is_standard_layout<OxideVec3>::value, "Vec3 must have a C layout");
static_assert(sizeof(OxideVec3) == 12, "Unexpected Vec3 size");

int main()
{
    OxideAbiTypeInfo info{};
    if (oxide_abi_version() != OXIDE_ABI_VERSION)
        return 1;
    if (oxide_abi_type_info(OXIDE_ABI_VEC3, &info) != OXIDE_STATUS_OK)
        return 2;
    return info.size == sizeof(OxideVec3) && info.alignment == alignof(OxideVec3) ? 0 : 3;
}
