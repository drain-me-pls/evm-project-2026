#include "character_definition.hpp"

const std::vector<CharacterDefinition>& CharacterCatalog::getAll()
{
    static const std::vector<CharacterDefinition> definitions{
        {1, "Warrior", 15, 2, 1},
        {2, "Archer", 8, 3, 3},
        {3, "Mage", 10, 4, 2}
    };

    return definitions;
}

std::string CharacterCatalog::toString(const CharacterDefinition& c) {
    return std::to_string(c.id) + ' '
    + c.name + ' '
    + std::to_string(c.maxHp) + ' '
    + std::to_string(c.damage) + ' '
    + std::to_string(c.range);
}

const CharacterDefinition* CharacterCatalog::findById(int id)
{
    for (const CharacterDefinition& definition : getAll()) {
        if (definition.id == id) {
            return &definition;
        }
    }

    return nullptr;
}
