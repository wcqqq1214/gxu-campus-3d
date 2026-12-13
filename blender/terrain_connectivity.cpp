// Rebuild Draco vertex connectivity using independent position/normal/UV maps.
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string_view>
#include <vector>
#include "draco/attributes/attribute_quantization_transform.h"
#include "draco/attributes/attribute_octahedron_transform.h"
#include "draco/compression/decode.h"
#include "draco/compression/expert_encode.h"

namespace d = draco;
using G = d::GeometryAttribute;

std::unique_ptr<d::Mesh> read_mesh(const std::string &data, bool integers) {
    d::Decoder decoder;
    if (integers) {
        decoder.SetSkipAttributeTransform(G::POSITION);
        decoder.SetSkipAttributeTransform(G::NORMAL);
        decoder.SetSkipAttributeTransform(G::TEX_COORD);
    }
    d::DecoderBuffer buffer;
    buffer.Init(data.data(), data.size());
    auto result = decoder.DecodeMeshFromBuffer(&buffer);
    if (!result.ok()) throw std::runtime_error(result.status().error_msg_string());
    return std::move(result).value();
}

void compress(const char *input, const char *output, bool lossless_position) {
    std::ifstream file(input, std::ios::binary);
    std::string bytes((std::istreambuf_iterator<char>(file)), {});
    auto mesh = read_mesh(bytes, false);
    auto portable = read_mesh(bytes, true);
    if (!mesh->DeduplicateAttributeValues()) throw std::runtime_error("attribute sharing failed");
    auto *position = mesh->attribute(mesh->GetNamedAttributeId(G::POSITION));
    std::vector<bool> protect(mesh->num_points());
    for (d::FaceIndex f(0); f < mesh->num_faces(); ++f) {
        auto face = mesh->face(f);
        for (int i = 0; i < 3; ++i) {
            auto a = face[i], b = face[(i + 1) % 3];
            if (position->mapped_index(a) == position->mapped_index(b)) {
                protect[a.value()] = protect[b.value()] = true;
            }
        }
    }
    // Edgebreaker would discard a face with two equal position indices.
    // Preserve such point identities even though their positions match.
    size_t next = position->size();
    position->Resize(next + std::count(protect.begin(), protect.end(), true));
    for (d::PointIndex i(0); i < mesh->num_points(); ++i) {
        if (!protect[i.value()]) continue;
        std::array<float, 3> value;
        position->GetMappedValue(i, value.data());
        d::AttributeValueIndex ix(next++);
        position->SetAttributeValue(ix, value.data());
        position->SetPointMapEntry(i, ix);
    }
    mesh->DeduplicatePointIds();
    d::ExpertEncoder encoder(*mesh);
    encoder.SetSpeedOptions(0, 0);
    bool float_position = true;
    for (auto semantic : {G::POSITION, G::NORMAL, G::TEX_COORD}) {
        auto *a = portable->GetNamedAttribute(semantic);
        if (!a || !a->GetAttributeTransformData()) continue;
        if (semantic == G::POSITION && lossless_position) continue;
        int id = mesh->GetNamedAttributeId(semantic);
        if (semantic == G::NORMAL) {
            d::AttributeOctahedronTransform oct;
            if (!oct.InitFromAttribute(*a)) throw std::runtime_error("unknown normal transform");
            encoder.SetAttributeQuantization(id, oct.quantization_bits());
        } else {
            d::AttributeQuantizationTransform q;
            if (!q.InitFromAttribute(*a)) throw std::runtime_error("unknown attribute transform");
            // Draco's SetVector uses std::to_string, losing small grid offsets.
            std::ostringstream origin, range;
            origin.precision(std::numeric_limits<float>::max_digits10);
            range.precision(std::numeric_limits<float>::max_digits10);
            for (float v : q.min_values()) origin << v << ' ';
            range << q.range();
            d::Options options;
            options.SetInt("quantization_bits", q.quantization_bits());
            options.SetString("quantization_origin", origin.str());
            options.SetString("quantization_range", range.str());
            encoder.options().SetAttributeOptions(id, options);
            if (semantic == G::POSITION) float_position = false;
        }
        if (float_position && semantic != G::POSITION) {
            auto status = encoder.SetAttributePredictionScheme(id, d::PREDICTION_DIFFERENCE);
            if (!status.ok()) throw std::runtime_error(status.error_msg_string());
        }
    }
    d::EncoderBuffer result;
    auto status = encoder.EncodeToBuffer(&result);
    if (!status.ok()) throw std::runtime_error(status.error_msg_string());
    std::ofstream out(output, std::ios::binary);
    out.write(result.data(), result.size());
    if (!out) throw std::runtime_error("cannot write encoded terrain");
}

int main(int argc, char **argv) {
    const bool lossless = argc == 4 && std::string_view(argv[3]) == "--lossless-position";
    if (argc != 3 && !lossless) return 2;
    try { compress(argv[1], argv[2], lossless); }
    catch (const std::exception &e) { std::cerr << e.what() << "\n"; return 1; }
}
